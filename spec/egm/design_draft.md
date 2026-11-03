# AVEN: one accountable personal agent inside UCI

* **Author:** Codex
* **Status:** Draft - Overview & Goals awaiting section approval
* **Date:** 2026-11-03
* **Workflow:** `egm-draft`, Step 2. Technical Plan, Alternatives Considered, Detailed Implementation and finalization have not been drafted or approved.

The authoritative conceptual baseline is [the approved concepts brief](persistent-personal-agent/concepts_brief.md) at commit `5f8616af0faa0cd411be270742f2790b50ab01e6`, SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`. [Final alignment](persistent-personal-agent/owner_alignment.md) and the owner's subsequent explicit selection of `egm-draft` authorize this drafting stage. The approved brief remains unchanged. Its earlier pending-alignment label is historical, not an unresolved approval.

This initial section follows the installed EGM design template. It establishes purpose, required outcomes and boundaries; it does not select a system architecture or establish implementation readiness. [Draft intake and evidence](persistent-personal-agent/drafting/intake.md) separates owner decisions, source observations, proposed contracts and open choices. [Section verification](persistent-personal-agent/drafting/overview_validation.json) records checks actually performed.

## Overview

AVEN should be a personal AI coworker that works toward outcomes for its user. A user can delegate work, leave the conversation, and later ask where it stands without reconstructing the plan or manually coordinating separate agents. UCI remains the single authority for accepting responsibility, enforcing the user's boundaries, evaluating contributions and accounting for the result.

A conversation is one place to request, inspect and discuss work. The responsibility is the durable account of what UCI accepted, across conversations, bounded assignments, execution attempts, supported interfaces and interruptions. Specialists and execution environments contribute to that account; they do not independently grant permissions or certify parent completion. The intended experience combines five pillars:

| Pillar | User outcome to preserve |
| --- | --- |
| Persistent identity and memory | Relevant context and continuity under the user's account, workspace, correction and deletion boundaries |
| Outcome ownership | Inspectable agreement about what AVEN will do, what it has achieved and what remains |
| Specialist intelligence | Appropriate bounded expertise with parent verification and coherent results |
| Autonomous execution | Authorized tools, browsers, computers and proactive work selected to fit the assignment |
| Trust and human control | Visible evidence, exact consequential decisions, meaningful controls and verifiable delivery |

The approved concept distinguishes persistent records, recoverable execution and provisioned continuous availability. Accepted responsibility must not disappear merely because a browser closes. Execution can progress only while its qualified host and dependencies are available. A stale running observation must not be presented as confirmed progress, and an unknown remote effect must not be blindly repeated to make the task appear active.

UCI's learning features, conversations, identity, memory, artifacts and manual task planning remain foundations. OpenDots supplies a reference for specialist coworker experiences and inspectable computer work; OpenMuse for outcome-oriented execution and return to results; OpenDuet for governed proactive intelligence and attention; OpenBot is a possible execution dependency. These roles do not require merging the applications or giving every specialist an always-on computer.

The selected first evaluation remains U2: **compare three Python API learning resources and deliver an evidence-backed recommendation and actionable study plan**. The broader AVEN goal also requires computer execution, approvals, proactivity, isolation and authenticated continuity. Passing U2 alone cannot demonstrate the whole platform.

## The Problem

Existing UCI mechanisms solve useful parts of this experience, but they do not by themselves establish ownership of a user outcome over multiple attempts. A persisted conversation, a replayable turn, a scheduled job and a task card have distinct meanings. None alone proves that all agreed deliverables were produced, supported by evidence, accessible to the intended user and delivered under the agreed conditions.

The [repository blueprint](../README.md) describes interactive CLI/WebSocket/SDK admission through the application service, while Partners and cron have distinct admission/history paths. Selected source reads confirm that interactive submission reservation is conditional on store capabilities; worker-loss recovery marks the turn failed; Partner backup execution replaces the returned local trace variables; and MCP transport retry/text mapping does not itself preserve a responsibility's effect certainty. These are bounded static observations, not runtime defects reproduced in this drafting stage. Their exact paths/read scopes are in the [intake](persistent-personal-agent/drafting/intake.md#repository-observations-and-reuse-candidates).

For the user, the missing contract appears when a long task is interrupted, a child returns an unsupported result, an approval becomes stale, a host stops, or a notification fails. Without one authoritative outcome account, the product can lose completed work, repeat an uncertain action, exceed an aggregate limit, show misleading progress, or require the user to reconcile multiple histories. Adding agents or tools without solving those obligations would leave the user managing the work.

The formal design must establish how UCI accepts responsibility, carries it through bounded planning/execution and returns trustworthy results. It must make partial completion, failure, waiting, cancellation and infrastructure limits explicit. It must preserve existing application behavior and expose meaningful decisions rather than hide unresolved reliability or authorization questions behind automation.

## Goals

The following goals carry the existing CAP-01 through CAP-10 obligations into formal drafting. The referenced checks are future evidence requirements; none is passed by this document.

| ID | Required product result and design obligation | Evidence required later |
| --- | --- | --- |
| CAP-01 | One explicitly accepted, owner/workspace-scoped responsibility with criteria, scope/record versions and the approved ten-state lifecycle; idempotent admission and controlled revision | A/B/G: duplicate/conflicting admission, permitted/forbidden transitions, revision races and same-parent continuity |
| CAP-02 | Specialists act within inherited capability/source/account/workspace/delegation/time/resource/output envelopes; proper grantors handle escalation and the parent validates results | A/D/F plus aggregate-budget and replacement checks; no self-granted authority or child-certified parent completion |
| CAP-03 | Evidence-backed useful results with owner-readable artifact versions, decisive claim support, explicit uncertainty and separate production, mechanical checks, substantive review and human acceptance | A and LOCAL-W13 through LOCAL-W20, including challenge findings and failed-verification cases |
| CAP-04 | Preserve committed responsibility, attempts, completed evidence and consumption across the qualified interruption boundary; reconcile unknown effects and reject stale dispatch | B and LOCAL-W06 through LOCAL-W12, including fresh stale-worker actions, lost receipts, restore and cancellation races |
| CAP-05 | Select the least-powerful qualified combination of API, service, browser, computer, terminal and file capabilities; retain credential, network, isolation, takeover, revocation, recovery and cleanup boundaries | C/F with a real isolated computer and enforcement evidence; a shell or mocked screenshot is insufficient |
| CAP-06 | Consequential approval binds the exact action/account/target/payload/version and current authority; changed or replayed approval cannot authorize a different effect | D/F with expiry, revocation, wrong-actor, changed-scope and consumed-approval crash cases |
| CAP-07 | Scheduled, authenticated event-driven and existing-goal contextual work has bounded admission, monitoring, opportunity identity, deduplication and attention policy | E/F: occurrence vs attempt vs delivery, feedback/overlap limits, quiet periods and no regeneration on notification failure |
| CAP-08 | Supported authenticated interfaces expose the same plan, attempts, artifacts, decisions and controls with freshness and centrally checked command versions | G/F: desktop/phone views, qualified other interfaces, offline/replay/revocation and stale-command cases |
| CAP-09 | Preserve existing learning, chat, identity, scoped memory, file-library and manual task behavior; make new responsibility admission explicit | Regression, compatibility, retention/correction/deletion and migration/restore evidence before a release decision |
| CAP-10 | Compare all three approved execution alternatives on common scope, authority, outputs, failure exercise and whole-lifecycle cost without assuming a winner | Comparative source/protocol evidence, owner decisions and later common A-G qualification; no capability-count shortcut |

The [acceptance plan](persistent-personal-agent/acceptance_plan.md) retains A-G, and [U2](persistent-personal-agent/u2_workload_decision.md) retains all twenty LOCAL-W checks. The [traceability record](persistent-personal-agent/requirements_traceability.md) carries GF-01 through GF-12 with implementation and independent closure still open. No historical finding is closed, and no unexecuted scenario is reclassified, by entering formal design.

The completed formal design must be coherent enough to review boundaries, data ownership, interfaces, transitions, failure/recovery behavior, security, observability, reuse/extension/new requirements and an actionable implementation plan. That is a later drafting deliverable after architecture decisions and section gates, not a claim about this initial section.

## Non-Goals

- Implementing application behavior, deploying infrastructure, connecting private accounts, spending on live workloads or performing external actions during this design stage.
- Replacing UCI's foundations, migrating its responsibility authority to an external platform, merging three applications, or creating a separate service/database for each logical concept without a demonstrated requirement.
- Treating all backends/stores/interfaces as interchangeable, granting every specialist the same powerful environment, or using documented limitations/idempotency as substitutes for mandatory dispatch authority enforcement.
- Promising continuous execution without qualified infrastructure, universal exactly-once remote effects, instant rollback of in-flight actions, hostile-tenant isolation from a local flag, or completion solely from an artifact hash or internal agent success.
- Automatically activating old task cards/conversations, monitoring unrestricted user data, inventing obligations through contextual proactivity, or resetting aggregate spend through retries/revisions/new sessions.
- Rewriting the approved brief, reconstructing unavailable historical reviews as original evidence, treating conceptual acceptance as implementation approval, or claiming U2/static documentation checks establish platform readiness.
- Selecting native mobile, replacing the existing transport, choosing a storage/deployment topology or adopting an external execution platform in Overview & Goals. Those decisions require evidence and explicit owner choices in the appropriate later section.

## Open Questions

These are retained design/product decisions, not unanswered questions about whether the owner authorized drafting. None is silently resolved here.

| Area | Decision required in subsequent drafting |
| --- | --- |
| Execution alternatives | UCI-native bounded execution; UCI plus a narrow persistent computer adapter; or UCI plus a bounded external platform. Keep UCI authority in every option; evaluate mechanisms, trade-offs and failure conditions before owner selection |
| Canonical data and dispatch | Responsibility-store ownership, relationship to existing conversation stores, atomic admission/dispatch, lease/fence protocol, reservation/effect/delivery consistency and restore boundary |
| Capability enforcement | Which current integrations can enforce required envelopes and non-bypassable dispatch, which need extension, and which need genuinely new execution/session facilities |
| U1/U3/U6 | First users, host placement, qualified availability, private-resource/account grants, provider/service data terms and complete operating cost |
| U2/U5 | Learner profile and resource shortlist; production money/time/concurrency/retry/monitoring/notification limits; distinguish proposed fixture values from owner policy |
| U4/U7 | Retention/correction/deletion and backup/migration expectations; supported audiences/interfaces, account linking, synchronization and stale-command/delivery semantics |
| Proactivity and operations | Trusted event/equivalence keys, contextual opportunity rules, quiet/urgent policies, failure/cleanup handling and useful progress/availability diagnostics |

Architecture decisions with more than one defensible answer will be presented as unranked options with mechanisms, consequences and failure conditions. Overview approval will authorize continuing to that design work; it will not select one of these alternatives or approve a complete design.

*Drafted with EGM. Only Overview, The Problem, Goals, Non-Goals and the associated open-question register are present in this initial section.*
