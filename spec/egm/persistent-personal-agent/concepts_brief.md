# One accountable personal agent inside UCI

* **Author:** Codex
* **Date:** 2026-11-04
* **State:** Corrective EGM brainstorm Step 3 candidate; explicit owner alignment on these revised bytes is pending

## Overview

UCI should accept an outcome, retain responsibility within its declared persistence boundary, progress the work while qualified execution infrastructure is available, use bounded specialists, and return evidence and useful artifacts when the user returns. A conversation is where the user asks and follows up. Responsibility is the durable record of what the product has agreed to do, across conversations, attempts and supported interfaces.

The user can see what was accepted, what has happened, the remaining limits, what needs a decision, and why a result is complete or incomplete. Browser disconnection does not cancel the responsibility. A sleeping execution host does stop progress; the product must say so. A failed worker may require safe replacement work, provider reconciliation, or a user decision.

Bring together the capabilities requested from OpenDots (specialist coworkers and inspectable work), OpenMuse (outcome ownership and return to results), and OpenDuet (proactive routines, attention and governed computer work). Preserve UCI's learning tools, scoped identity, memory, artifacts and conversations. OpenBot is a possible dependency and execution platform to compare, not a substitute for the three requested sources.

The selected first evaluation remains: **compare three Python API learning resources and deliver an evidence-backed recommendation and actionable study plan**. This evaluates part of a broader personal agent. It does not make learning-resource comparison the product's only purpose.

This document is newly written under the owner's instruction to proceed locally without the missing cloud commit. [Workflow state](workflow_state.md) records that decision. Historical evidence remains in the [handoff](../handoff/HANDOFF.md).

### The personal experience and five pillars

AVEN is the user's AI coworker: it should understand an outcome, carry bounded responsibility, and let the user return with "Where did we get to?" without reconstructing the work. UCI remains the single responsibility authority. Planning, specialists and execution environments serve that experience; they are not the product's end goal.

The five guiding pillars are **persistent identity and memory**, **outcome ownership**, **specialist intelligence**, **autonomous execution**, and **trust and human control**. The responsibility record connects relevant user context, agreed work, bounded contributions, actions, evidence and decisions. Memory use remains scoped, correctable and subject to retention/deletion rules; it is not unrestricted monitoring or the task ledger. Future architectural choices must improve these pillars without introducing services merely to mirror the concepts.

## Analysis

### What the existing product supplies

The [source study](source_study.md) confirms interactive turn admission, scoped conversation stores, event replay, subagent drivers, tools, sandbox choices, task cards, scheduled work and channel adapters. These are reusable seams. Their lifetimes and authority differ: interactive turns use the application service, while Partners and cron have separate execution paths. A task card's `done` value cannot certify an external result.

The missing product contract is acceptance and ownership of an outcome across those seams. Turn replay does not decide which work remains, reconcile an external write, preserve a whole assignment's attempt history, or verify that a delivered report supports its recommendation. Adding a background loop without those contracts would hide the failure modes behind a progress label.

### The user journey

1. The user requests an outcome in an authenticated surface. The product proposes its deliverables, scope, permitted sources/actions, limits and execution placement. Ambiguous requests remain proposals; ordinary chat and old task cards do not automatically activate work.
2. Acceptance creates a receipt with one responsibility identity and the agreed version of scope and criteria. Repeated submission with the same request identity returns the same receipt; changed payloads under that identity are rejected. Later scope changes are explicit revisions.
3. A planner creates only the assignments needed. For U2, one track investigates curriculum and exercises, and another investigates access, cost, accessibility and maintenance. Synthesis compares all three resources, and a separate challenge pass checks decisive claims against the sources.
4. Each specialist receives a versioned authority envelope from its assignment: permitted capabilities/tools and sources, account/workspace boundaries, time/resource reservations, output contract and delegation restrictions. A specialist definition can be reused; each execution has a distinct attempt. It may act autonomously inside that envelope, but requests additional authority from the parent rather than expanding it. The parent verifies its result before counting it toward the outcome.
5. Progress names meaningful completed work, the active attempt, remaining work, uncertainty, host availability and the next expected step. A heartbeat alone is never evidence of useful progress. The user can pause, cancel, revise scope, or inspect the evidence.
6. When an action needs approval, the user sees its exact meaningful payload, target, account, consequence and expiry. Approval is bound to that action version and is checked again against current access. A conversation reply saying "yes" without this binding is insufficient.
7. Restart first reconstructs durable state and reconciles outstanding effects. Completed evidence stays intact. Failed attempts remain visible. Safe replacement uses a new attempt and the same responsibility. Unknown effects block automatic repetition.
8. Delivery links owner-readable, versioned artifacts and distinguishes produced, mechanically checked, substantively reviewed, and human accepted. A partial safe result is identified as partial; it does not satisfy a missing decisive requirement.

### Concepts with separate lifetimes

| Concept | Why it must exist | What it does not require |
| --- | --- | --- |
| Responsibility | Agreed outcome, owner, scope revision, limits and completion criteria outlive a turn | A new microservice |
| Assignment | Bounded piece of work and expected output | A permanent coworker or computer for every task |
| Attempt | One concrete execution, with backend/session/turn identity, lease, usage and outcome | A new top-level user task |
| Effect intent | Exact proposed external action, its approval and reconciliation identity | Treating every thought or progress event as an effect |
| Artifact and delivery | Immutable result version, verification and audience-specific receipt | Replacing existing storage or conversation systems |

These are logical records. A compact service and qualified transactional store may own them. Component count follows operational need, rather than the number of nouns.

### Parent responsibility lifecycle

The following states are conceptual contracts, not a claim about existing UCI code. UCI's responsibility controller is the sole writer of canonical transitions: it enforces authenticated owner decisions or explicitly granted policy, current scope/record versions, worker fencing and the guards below. Specialists report observations and results; they cannot move the parent to completion. Except for explicit scope-revision admission described below, any transition not listed is refused. Budget, permission or safety constraints may narrow execution without asking for broader authority.

| State | Meaning | Permitted next states and authority |
| --- | --- | --- |
| `proposed` | Interpreted outcome, not accepted; no execution authority | `accepted` after owner approval or a matching standing admission policy; `cancelled` on authorized withdrawal |
| `accepted` | Scope, criteria, envelope and durable dispatch eligibility committed; receipt issued | `planning` by the controller; `waiting` if blocked; `paused`/`cancelled` on authorized control |
| `planning` | Parent prepares or revises bounded assignments inside the accepted scope | `running` when eligible work is claimed; `waiting` if blocked; `paused`/`cancelled`; terminal classification after verification |
| `running` | Authorized assignment execution is outstanding within the current responsibility revision; worker ownership and useful progress are separate facts | `planning` for bounded replanning; `waiting` when remaining progress is blocked; `paused`/`cancelled`; terminal classification after verification |
| `waiting` | No eligible forward work can progress; reason and next required event are recorded | `planning`/`running` after the controller validates resolution; `paused`/`cancelled`; terminal classification when the result can be established |
| `paused` | Deliberate suspension; no new forward dispatch | `planning`/`running`/`waiting` only on authorized resume after revalidation; `cancelled`; no automatic resume merely because a worker restarts |
| `completed` | All agreed completion predicates for this scope version are satisfied | `accepted` only through explicit owner-approved scope revision; otherwise terminal for this revision |
| `partially_completed` | A useful verified subset is retained, but decisive requirements remain unmet and current work has ended | Same revision rule; never an alias for successful completion |
| `failed` | No qualifying useful subset and no permitted path remains to satisfy the outcome under current conditions | Same revision rule; a failed child attempt alone is insufficient |
| `cancelled` | Authorized owner/controller ended forward work and withdrew unsent delivery | Same revision rule; outstanding operations/receipts remain reconcilable, without silently resuming work |

"Terminal classification" means the controller may choose `completed`, `partially_completed` or `failed` only using the completion/closure guards in [the lifecycle contract](execution_and_security.md#parent-lifecycle-and-transition-authority). A still-possible retry or pending decision normally leaves the parent running or waiting; a useful subset with active remaining work is not yet terminal partial completion. Queued dispatch and cancellation acknowledgements belong to assignment/attempt/control records, rather than adding parent services or states.

Acceptance is idempotent by authenticated owner/workspace/request ID and payload. Scope revisions append an immutable `scope_version` with approval, criteria and envelope; an independent `record_version` guards concurrent commands. Admission of an owner-approved material revision fences incompatible work and invalidates mismatching approvals. For a paused responsibility, admit the valid revised scope while keeping the parent `paused` by default: revision approval does not grant resume authority or forward dispatch. The owner may explicitly authorize revision plus resumption together, but the record must distinguish the revision approval from the resume authorization and bind both to their scope/control versions. Resume follows the existing guarded transitions only after current scope, grants, reservations, unresolved effects and authority are revalidated. Expected scope/record versions serialize concurrent revision, pause and resume commands; a stale decision cannot undo a newer pause or authorize changed scope. Other accepted or terminal work returns to `accepted` on explicit revision admission; cancelled work additionally needs explicit reopening authority, otherwise the revision remains a proposal. A worker restart or routine trigger cannot supply resume/reopening. Revision never rewrites earlier acceptance, result, consumption or uncertain effects, erases reservations, or bypasses cancellation and exact-action approval safeguards. Bounded replanning inside the agreed envelope does not require a new scope revision. Widening scope, budget, sources, accounts or permissions requires the relevant owner authority and grants.

An assignment has its own queued/active/result-validation/closed status; an attempt records one execution and its succeeded, failed, interrupted, cancelled or unknown outcome. Neither automatically determines the parent state. Before parent completion, UCI verifies the current scope's required artifacts and substantive predicates, validates specialist evidence, resolves forward-execution effects, ensures no outstanding attempt can issue further forward effects, and checks the agreed delivery condition. Optional notifications may remain separate pending/unknown delivery records only when they are not a completion predicate. Partial/failed closure may retain an explicitly unresolved effect under limited reconciliation authority, never permission to restart the goal. Only explicitly authorized, bounded receipt recording, read-only lookup and pre-authorized containment/cleanup may continue; current identity/workspace, retained grants/policy, original action/attempt identity, expiry/revocation and recovery reserve/aggregate limits still apply. Maintenance appends evidence without reopening or changing the terminal classification. Exhausted recovery reserve stops further automated maintenance and exposes the unresolved obligation for an informed decision. Human acceptance is required only if it was an agreed predicate; otherwise it remains a separate, unset decision. Pause/cancel races, late results and recovery retain their history.

### Persistence, recovery and availability

**A. Persistent responsibility/history** preserves accepted scope, plans, attempts, decisions, evidence, artifacts and delivery records across browser closure and qualified storage restarts. **B. Recoverable execution** adds durable dispatch, atomic leases, changing fencing tokens, checkpoints and effect reconciliation so eligible work can resume when infrastructure returns. **C. Continuous execution availability** requires separately provisioned, qualified infrastructure and dependencies. A does not prove B; neither proves C.

Browser closure ends a view, not accepted work. Application/worker restart reconstructs committed records and reconciles outstanding intents before claiming eligible work; incomplete non-durable computation may be repeated only safely and within budget. Host unavailability prevents progress even when records survive. Host/storage loss beyond qualified persistence requires backup/restore, not an automatic survival promise. An unreachable host cannot reliably write its own outage status: other interfaces show last observed state, last meaningful checkpoint, last contact, freshness and `available`/`unavailable`/`unknown` execution availability, with an explicit impediment to progress. They must not present a stale "running" snapshot as confirmed activity.

### Capability-based execution and specialist autonomy

The planner requests the least powerful qualified capability combination that meets an assignment, within its inherited envelope. API retrieval, connected-service operations, browser interaction, isolated computer sessions, terminal execution and file access are distinct grants; a computer session does not imply all of them. An in-process execution router can perform this selection; it is a logical boundary, not a required new service. Every autonomous mutating dispatch needs an enforced, non-bypassable current-authority check; idempotency, cancellation or documenting weaker guarantees cannot replace it. An adapter that cannot enforce this is not qualified for autonomous mutation. [Capability contracts](execution_and_security.md#capability-based-execution-selection) define isolation, credential/network access, workspace ownership, session expiry, takeover, revocation, recovery and cleanup.

Research may use read-only APIs/document access; an interactive site may need a browser; a code analysis may need scoped repository files and an isolated terminal. Sending a message needs the named connected account and exact-action approval where policy requires it. If a narrow path fails, the specialist returns evidence and a request to the parent; it cannot silently switch to a more privileged account, browser, shell or platform. Parent approval alone cannot grant an account or permission the owner has not delegated. Results remain untrusted contributions until the parent checks the output contract, evidence and unresolved effects.

### Governed proactive intelligence

Scheduled intelligence acts at an authorized time; event-driven intelligence responds to an authenticated, permitted source event; contextual intelligence identifies a bounded next action within an existing authorized responsibility. Each needs a versioned admission policy stating purpose, trigger/source, allowed work, owner/workspace, envelope, limits, expiry, audience and attention rules. Monitoring itself requires authorized sources and budget. A contextual opportunity outside the current outcome becomes a proposal for the user, not an automatically accepted obligation.

A routine occurrence or trigger opportunity is distinct from its execution attempts and from notification delivery. Its stable identity survives redelivery, restart and retries; policy prevents overlap, feedback loops and repeated equivalent contextual work. An occurrence may attach work to an existing responsibility, or admit one under an explicit standing policy; it cannot freely invent a new goal. Failure to deliver a notification retries only delivery, subject to uncertain-effect reconciliation; it does not regenerate completed work. Quiet periods defer ordinary notices, with only expressly authorized urgent exceptions. The owner can inspect why work was triggered, change or revoke policy, pause it, and make consequential decisions. [Proactive contracts](execution_and_security.md#proactive-admission-occurrences-and-attention) set these boundaries.

### Assurance and user control

Execution state, artifact assurance, delivery and human acceptance are separate dimensions. `running` means authorized assignment execution is outstanding within the current responsibility revision. It does not prove a current worker lease, available host or useful progress. Report worker/lease ownership as active, expired, absent or unknown; the fencing/authority version; observed host/dependency availability; the last meaningful checkpoint and observation freshness; and unresolved in-flight effects/attempts separately. If the host cannot be reached, a last-known running state is labelled stale/unknown. When no eligible forward work or independent assignment can progress, the controller records `waiting` with the blocker; lease loss alone is not a new parent state. "Paused" prevents new forward dispatch, but an already issued remote operation may still finish. "Cancelled" ends new work and marks unsent delivery withdrawn; it does not undo a completed remote action. Pending results from in-flight actions are recorded and reconciled after cancellation.

For an artifact, produced means bytes exist; mechanical checks cover integrity, format, access and references; substantive review covers whether the evidence supports the conclusions; human accepted means an explicit owner decision on that version. The product may finish an agreed machine-verifiable outcome without silently claiming human acceptance. A later revision creates a new version and preserves the earlier decision.

Supported authenticated interfaces are views and controls over the same responsibility. A user moving from desktop web to phone web should see the same scope/version, plan, progress, completed assignments, artifacts and pending decisions; inspect, approve where supported, pause/cancel and continue the conversation without starting over. Commands are checked centrally against current authority and version. Offline or stale views disclose freshness; reconnect/replay reconciles commands without applying an obsolete decision to a changed action. Native mobile and any IM/CLI approval surface still require explicit qualification under G.

The [execution and security requirements](execution_and_security.md) specify stale-worker fencing, dispatch uncertainty, approval binding, budget reservations and scoped access. [The acceptance plan](acceptance_plan.md) defines observable checks for each capability. These are proposed contracts, not implemented guarantees.

## Goals vs. Non-Goals

In scope are explicit outcome admission; bounded specialist delegation; persistent attempts and evidence; recovery with effect reconciliation; owner-scoped artifacts; exact-action review; authenticated continuity; proactive routines with deduplication and notification policy; and a real, isolated computer capability when required.

Preserve existing chat, manual task planning, learning features, identity, file library and memory. Existing clients continue working without opting into outcome execution. Persistent personal-agent operations may be initially unavailable on unqualified hosts or stores, with an explicit reason instead of a weaker silent fallback.

This concept does not authorize replacing UCI with three merged apps, adding three competing product authorities, giving every specialist an always-on desktop, claiming AG-UI parity without a mapping, or transplanting a native mobile app into the responsive web shell. It does not promise progress while the host sleeps, universal exactly-once external actions, production multi-user isolation from a local shell flag, or autonomous purchases/account connection as part of U2.

## Alternatives Weighed

The analyses below remain subject to the later owner records: [D04 selects E-A for continued formal design](drafting/decisions/d04_native_bounded_execution.md), with E-B retained if native computer/isolation/lifecycle/security requirements cannot be met adequately, and E-C retained if comparative evidence establishes a material capability, reliability or lifecycle-cost advantage under UCI authority. No alternative is claimed qualified or empirically superior. This corrective Step 3 pass preserves those dispositions and does not resume formal drafting.

### 1. UCI-native bounded execution: owner-selected design direction

Reuse UCI's scoped application and tool seams, and add responsibility ownership, bounded dispatch, evidence and delivery above them. Start with a qualified single-host evaluation store and one execution authority. An in-process worker can be the first design candidate if crash/restart tests establish the required durability; a separate worker process is justified by availability and resource needs, not assumed upfront.

This minimizes migration and preserves product behavior. Its strongest objection is substantial custom engineering: turn recovery, MCP semantics, Partner fallback, cross-process memory, leases and aggregate quotas need work. Reuse of existing code is not evidence that this option is cheaper overall. Reject it if the common acceptance exercise requires disproportionately rebuilding platform capabilities or cannot meet isolation and operations needs.

### 2. UCI with a narrow persistent computer adapter

Keep UCI as responsibility authority and call a separately qualified computer service for browser, shell and file operations. Map owner/workspace and computer/session identities explicitly. Retain action intent, current grants, takeover state and receipts in the UCI account of the work.

This can reuse hard computer infrastructure while keeping the product coherent. Its strongest objection is split failure and state: computer persistence does not reconcile actions, secure credentials or confer approval correctness. [OpenDots' pinned service](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/computer-service.ts) illustrates permission and endpoint checks; UCI still needs its own scoped integration. Reject any adapter that cannot expose action identity, isolation, revocation and interrupted-effect evidence. The public U2 workload alone may not need a persistent browser; scenario C supplies a separate real computer exercise.

### 3. UCI with a bounded external execution platform

Delegate bounded assignments to a platform such as the bundled OpenBot runtime. UCI remains responsible for admission, authority, parent state and final assurance. Translate remote jobs, grants, approvals, budgets, artifacts and cancellation through a versioned adapter. Unknown remote completion remains unknown locally until reconciled.

This may reduce runtime construction while adding identity, data, deployment, service, protocol and recovery costs. [The bundled approval executor](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/approvals/execute.ts) demonstrates re-entry checks; it does not establish compatibility with UCI accounts. Reject dual independent authorities that can both declare the same outcome complete. Transferring responsibility authority away from UCI would be a new owner-directed product decision outside these three alternatives; it is not implied by using OpenBot.

### Selection rule

Compare all three on the same U2 inputs, permission policy, whole-responsibility budget, output checks and interruption fixture, plus A-G. Measure construction and operational burden, verified usefulness, recovery behavior, isolation, data dependencies and user control. Use the least costly option that meets the required capabilities; do not mark an untested option the winner. A study-only tool path may pass U2 and still fail computer, proactive or interface requirements. D04 selects E-A as a design direction, not a verified implementation or comparative winner; E-B and E-C remain credible retained alternatives under its conditions.

## Key Decisions & Staging for Next Steps

Owner decisions already made: the unified personal coworker direction, five pillars, UCI foundations, three named capability references and U2 remain accepted; work continues on `work` without waiting for cloud provenance. The [prior final alignment](owner_alignment.md) applies to the exact brief at `5f8616af0faa0cd411be270742f2790b50ab01e6`, not these corrective bytes. [D01-B](drafting/decisions/d01_independent_admission.md) governs atomic independent canonical admission and repairable projections; [D02-A](drafting/decisions/d02_host_dependent_recovery.md) governs initial host-dependent persistence/recovery; [D03-B](drafting/decisions/d03_dedicated_embedded_ledger.md) governs a dedicated embedded responsibility-ledger ownership/lifecycle boundary, without selecting an engine or deployment. UCI remains sole parent authority. This corrected brief needs explicit owner alignment. Remaining learner inputs, production limits and physical deployment are not inferred owner decisions.

Proposed defaults for a later evaluation are synthetic non-admin users, public read-only resources, no paid enrollment, deterministic fixture effects, and explicit finite limits recorded before execution. These reduce dependence on private accounts while leaving security and computer tests meaningful. They do not authorize a live run or determine production policy.

Staging keeps the whole product goal visible:

1. Establish responsibility admission, persistence, attempts and bounded dispatch, with failure, scope and stale-worker checks. Exit evidence: A/B/F on a controlled local fixture; no external-write claim.
2. Exercise U2 acquisition, synthesis, independent challenge and owner-readable delivery using the recorded evaluation configuration. Exit evidence: LOCAL-W01 through LOCAL-W20 and explicit machine/substantive assurance. Useful output and safe failure are separate findings.
3. Qualify exact-action approval, a real isolated computer and human takeover; separately qualify routine admission and delivery deduplication. Exit evidence: C/D/E, including unknown effects and permission revocation.
4. Add supported authenticated interfaces to the same responsibility authority. Exit evidence: G, replay, account linking and revocation, plus regression coverage of existing learning/chat/manual tasks.

These are concept milestones, not an implementation plan or a declaration of A-G success. Formal design must choose storage and deployment support, transaction boundaries, adapter protocols, error semantics, retention/deletion, migration and tests before coding.

Open product decisions U1-U7 remain in [workflow state](workflow_state.md), subject to D01-D04. Later formal work must qualify D03's physical repository and D01's canonical commit, durable dispatch/claim and handoff enforcement; capability/credential/session adapters; proactive event identity and attention policy; interface synchronization; and retention/restore semantics. Engine, schema, lease/gateway protocol, provider, worker placement and topology remain unselected. Provisioned continuous availability remains a possible future capability rather than the initial promise. E-A remains unqualified and E-B/E-C retained; none has comparative runtime evidence here. U2 success will demonstrate one workload, not the complete AVEN platform.

The handoff's historical six-reviewer result had four ready for alignment and two requesting revision, with 37 reported Major findings. Those raw reports are unavailable. [Traceability](requirements_traceability.md) retains all twelve summarized GF obligations, with no finding independently closed. The [prior focused independent reviews](refinement_review.md) apply only to their frozen inputs, not this corrected candidate. [The corrective dispositions](corrective-refinement-2026-11-04/lr_dispositions.md) record author self-review only; no new independent or Goldfish review was run.

The main unresolved objections are external-effect ambiguity across unqualified backends; responsibility-store consistency across existing conversation stores; and an unproven cost/availability/isolation choice among the alternatives. A concept can state these contracts, but only implementation and controlled execution can establish them. The next decision is owner alignment on this concrete brief; the subsequent EGM handoff choice remains separate.
