# One accountable personal agent inside UCI

* **Author:** Codex
* **Date:** 2026-11-03
* **State:** New local concept, EGM brainstorm Step 3; awaiting artifact alignment

## Overview

UCI should accept an outcome, keep responsibility while its execution host is available, use bounded specialist work, and return evidence and useful artifacts when the user returns. A conversation is where the user asks and follows up. Responsibility is the durable record of what the product has agreed to do, across conversations, attempts and supported interfaces.

The user can see what was accepted, what has happened, the remaining limits, what needs a decision, and why a result is complete or incomplete. Browser disconnection does not cancel the responsibility. A sleeping execution host does stop progress; the product must say so. A failed worker may require safe replacement work, provider reconciliation, or a user decision.

Bring together the capabilities requested from OpenDots (specialist coworkers and inspectable work), OpenMuse (outcome ownership and return to results), and OpenDuet (proactive routines, attention and governed computer work). Preserve UCI's learning tools, scoped identity, memory, artifacts and conversations. OpenBot is a possible dependency and execution platform to compare, not a substitute for the three requested sources.

The selected first evaluation remains: **compare three Python API learning resources and deliver an evidence-backed recommendation and actionable study plan**. This evaluates part of a broader personal agent. It does not make learning-resource comparison the product's only purpose.

This document is newly written under the owner's instruction to proceed locally without the missing cloud commit. [Workflow state](workflow_state.md) records that decision. Historical evidence remains in the [handoff](../handoff/HANDOFF.md).

## Analysis

### What the existing product supplies

The [source study](source_study.md) confirms interactive turn admission, scoped conversation stores, event replay, subagent drivers, tools, sandbox choices, task cards, scheduled work and channel adapters. These are reusable seams. Their lifetimes and authority differ: interactive turns use the application service, while Partners and cron have separate execution paths. A task card's `done` value cannot certify an external result.

The missing product contract is acceptance and ownership of an outcome across those seams. Turn replay does not decide which work remains, reconcile an external write, preserve a whole assignment's attempt history, or verify that a delivered report supports its recommendation. Adding a background loop without those contracts would hide the failure modes behind a progress label.

### The user journey

1. The user requests an outcome in an authenticated surface. The product proposes its deliverables, scope, permitted sources/actions, limits and execution placement. Ambiguous requests remain proposals; ordinary chat and old task cards do not automatically activate work.
2. Acceptance creates a receipt with one responsibility identity and the agreed version of scope and criteria. Repeated submission with the same request identity returns the same receipt; changed payloads under that identity are rejected. Later scope changes are explicit revisions.
3. A planner creates only the assignments needed. For U2, one track investigates curriculum and exercises, and another investigates access, cost, accessibility and maintenance. Synthesis compares all three resources, and a separate challenge pass checks decisive claims against the sources.
4. Each dispatch is bounded by current grants, assignment scope, time and aggregate consumption. A specialist definition can be reused; every actual execution has a distinct attempt linked to the responsibility. Child work cannot enlarge its own authority.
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

### Assurance and user control

Execution state, artifact assurance, delivery and human acceptance are separate dimensions. "Running" means a current worker holds authority. "Waiting" identifies a decision, dependency or uncertain effect. "Paused" prevents new dispatch, but an already issued remote operation may still finish. "Cancelled" ends new work and marks unsent delivery withdrawn; it does not undo a completed remote action. Pending results from in-flight actions are recorded and reconciled after cancellation.

For an artifact, produced means bytes exist; mechanical checks cover integrity, format, access and references; substantive review covers whether the evidence supports the conclusions; human accepted means an explicit owner decision on that version. The product may finish an agreed machine-verifiable outcome without silently claiming human acceptance. A later revision creates a new version and preserves the earlier decision.

The [execution and security requirements](execution_and_security.md) specify stale-worker fencing, dispatch uncertainty, approval binding, budget reservations and scoped access. [The acceptance plan](acceptance_plan.md) defines observable checks for each capability. These are proposed contracts, not implemented guarantees.

## Goals vs. Non-Goals

In scope are explicit outcome admission; bounded specialist delegation; persistent attempts and evidence; recovery with effect reconciliation; owner-scoped artifacts; exact-action review; authenticated continuity; proactive routines with deduplication and notification policy; and a real, isolated computer capability when required.

Preserve existing chat, manual task planning, learning features, identity, file library and memory. Existing clients continue working without opting into outcome execution. Persistent personal-agent operations may be initially unavailable on unqualified hosts or stores, with an explicit reason instead of a weaker silent fallback.

This concept does not authorize replacing UCI with three merged apps, adding three competing product authorities, giving every specialist an always-on desktop, claiming AG-UI parity without a mapping, or transplanting a native mobile app into the responsive web shell. It does not promise progress while the host sleeps, universal exactly-once external actions, production multi-user isolation from a local shell flag, or autonomous purchases/account connection as part of U2.

## Alternatives Weighed

### 1. UCI-native bounded execution: provisional comparison baseline

Reuse UCI's scoped application and tool seams, and add responsibility ownership, bounded dispatch, evidence and delivery above them. Start with a qualified single-host evaluation store and one execution authority. An in-process worker can be the first design candidate if crash/restart tests establish the required durability; a separate worker process is justified by availability and resource needs, not assumed upfront.

This minimizes migration and preserves product behavior. Its strongest objection is substantial custom engineering: turn recovery, MCP semantics, Partner fallback, cross-process memory, leases and aggregate quotas need work. Reuse of existing code is not evidence that this option is cheaper overall. Reject it if the common acceptance exercise requires disproportionately rebuilding platform capabilities or cannot meet isolation and operations needs.

### 2. UCI with a narrow persistent computer adapter

Keep UCI as responsibility authority and call a separately qualified computer service for browser, shell and file operations. Map owner/workspace and computer/session identities explicitly. Retain action intent, current grants, takeover state and receipts in the UCI account of the work.

This can reuse hard computer infrastructure while keeping the product coherent. Its strongest objection is split failure and state: computer persistence does not reconcile actions, secure credentials or confer approval correctness. [OpenDots' pinned service](https://github.com/CopilotKit/OpenDots/blob/3e10a7b5fb546aa760111fffba492c0fec1628a7/src/server/computer-service.ts) illustrates permission and endpoint checks; UCI still needs its own scoped integration. Reject any adapter that cannot expose action identity, isolation, revocation and interrupted-effect evidence. The public U2 workload alone may not need a persistent browser; scenario C supplies a separate real computer exercise.

### 3. UCI with a bounded external execution platform

Delegate bounded assignments to a platform such as the bundled OpenBot runtime. Keep UCI responsible for acceptance and final assurance unless a separate, explicit authority migration is chosen. Translate remote jobs, grants, approvals, budgets, artifacts and cancellation through a versioned adapter. Unknown remote completion remains unknown locally until reconciled.

This may reduce runtime construction while adding identity, data, deployment, service, protocol and recovery costs. [The bundled approval executor](https://github.com/CopilotKit/OpenDuet/blob/f52288fff5ccdbd3de428d573d9f026fce5ff480/openbot/server/src/approvals/execute.ts) demonstrates re-entry checks; it does not establish compatibility with UCI accounts. Reject dual independent authorities that can both declare the same outcome complete without reconciliation. If broader platform ownership wins, specify migration and rollback before adoption.

### Selection rule

Compare all three on the same U2 inputs, permission policy, whole-responsibility budget, output checks and interruption fixture, plus A-G. Measure construction and operational burden, verified usefulness, recovery behavior, isolation, data dependencies and user control. Use the least costly option that meets the required capabilities; do not mark an untested option the winner. A study-only tool path may pass U2 and still fail computer, proactive or interface requirements. No architecture has been selected by this concept.

## Key Decisions & Staging for Next Steps

Owner decisions already made: capabilities from the three named projects; retain UCI foundations; the U2 outcome and its criteria; work on branch `work`; continue locally without waiting for cloud provenance. The remaining learner profile, numeric limits, resource shortlist and deployment are not personal requirements already supplied by the owner.

Proposed defaults for a later evaluation are synthetic non-admin users, public read-only resources, no paid enrollment, deterministic fixture effects, and explicit finite limits recorded before execution. These reduce dependence on private accounts while leaving security and computer tests meaningful. They do not authorize a live run or determine production policy.

Staging keeps the whole product goal visible:

1. Establish responsibility admission, persistence, attempts and bounded dispatch, with failure, scope and stale-worker checks. Exit evidence: A/B/F on a controlled local fixture; no external-write claim.
2. Exercise U2 acquisition, synthesis, independent challenge and owner-readable delivery using the recorded evaluation configuration. Exit evidence: LOCAL-W01 through LOCAL-W20 and explicit machine/substantive assurance. Useful output and safe failure are separate findings.
3. Qualify exact-action approval, a real isolated computer and human takeover; separately qualify routine admission and delivery deduplication. Exit evidence: C/D/E, including unknown effects and permission revocation.
4. Add supported authenticated interfaces to the same responsibility authority. Exit evidence: G, replay, account linking and revocation, plus regression coverage of existing learning/chat/manual tasks.

These are concept milestones, not an implementation plan or a declaration of A-G success. Formal design must choose storage and deployment support, transaction boundaries, adapter protocols, error semantics, retention/deletion, migration and tests before coding.

Open product decisions U1-U7 remain in [workflow state](workflow_state.md). The handoff's historical six-reviewer result had four ready for alignment and two requesting revision, with 37 reported Major findings. The raw reports are unavailable. [Traceability](requirements_traceability.md) retains all twelve summarized GF obligations, with no finding marked independently closed. No fresh Goldfish review is claimed.

The main unresolved objections are external-effect ambiguity across unqualified backends; responsibility-store consistency across existing conversation stores; and an unproven cost/availability/isolation choice among the alternatives. A concept can state these contracts, but only implementation and controlled execution can establish them. The next decision is owner alignment on this concrete brief; the subsequent EGM handoff choice remains separate.
