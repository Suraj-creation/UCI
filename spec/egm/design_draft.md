# AVEN: one accountable personal agent inside UCI

* **Author:** Codex
* **Status:** Formal drafting resumed from the newly aligned corrected concept; Technical Plan reconciliation below awaits section review; earlier approved bodies and D01-D04 decisions preserved
* **Date:** 2026-11-03
* **Workflow:** `egm-draft`, revisiting Step 3 for a versioned Technical Plan reconciliation before resuming consequential owner gates. D01-B, D02-A, D03-B and D04 E-A remain governing. Physical engine/schema, placement, transport, handoff protocol, provider and topology remain unselected. Detailed Implementation is unstarted and requires the remaining decisions and separate authorization.
* **Current approval/gate date:** 2026-11-04
* **Target deliverable:** AVEN / UCI — Implementation Specification, constructed through the installed section and owner-decision gates; not complete or implementation-ready

All three approved section bodies are preserved unchanged, including Alternatives Considered and its historical option statuses. Earlier pending-review/selection statements inside them describe their checkpoints. [The section approval receipt](persistent-personal-agent/drafting/alternatives_owner_approval.md) and later decision receipts record the explicit owner decisions; [the live register](persistent-personal-agent/drafting/owner_decisions.md) records what remains unresolved. Section approval is distinct from later owner choices and from complete-design approval.

The authoritative conceptual baseline is now [the corrected approved brief](persistent-personal-agent/concepts_brief.md), SHA256 `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c`, bound by [its exact-byte alignment receipt](persistent-personal-agent/alignments/corrected_step3_2026-11-04.md). The owner has explicitly selected `egm-draft` again; [the corrected re-intake](persistent-personal-agent/drafting/reintake_corrected_2026-11-04.md) records that handoff, scope and current gate. The aligned file remains unchanged in the `work` working tree at context HEAD `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`; it is not claimed contained in that commit. Its pre-approval label is historical. The older `5f8616af0faa0cd411be270742f2790b50ab01e6` / `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db` approval and intake remain preserved predecessors.

The initial section follows the installed EGM design template and establishes purpose, required outcomes and boundaries without selecting an architecture or establishing implementation readiness. [Initial intake](persistent-personal-agent/drafting/intake.md) and [initial-section verification](persistent-personal-agent/drafting/overview_validation.json) describe the historical Overview checkpoint. [Technical evidence](persistent-personal-agent/drafting/technical_evidence.md) and [Technical Plan verification](persistent-personal-agent/drafting/technical_validation.json) retain that investigation; [Alternatives section verification](persistent-personal-agent/drafting/alternatives_validation.json) retains the approved Alternatives checkpoint and its preservation checks.

[Earlier approval and owner-gate verification](persistent-personal-agent/drafting/owner_gate_validation.json) records the preceding approval/decision-register checkpoint. Those evidence files remain unchanged and describe their recorded snapshots, not newly executed qualification.

[The D01 decision receipt](persistent-personal-agent/drafting/decisions/d01_independent_admission.md) records the governing admission policy and its limits; [D01 verification](persistent-personal-agent/drafting/d01_validation.json) preserves that checkpoint, at which D02 was pending. Those records and all approved section bodies remain unchanged; the later D02 receipt and live register carry the current availability decision and next gate.

[The D02 decision receipt](persistent-personal-agent/drafting/decisions/d02_host_dependent_recovery.md) records the initial availability promise; [D02 verification](persistent-personal-agent/drafting/d02_validation.json) retains the checkpoint at which D03 was pending. Those records remain unchanged; the later D03 receipt and live register carry the current arrangement decision and next gate. No approved section body is rewritten.

[The D03 decision receipt](persistent-personal-agent/drafting/decisions/d03_dedicated_embedded_ledger.md) records the repository-arrangement choice and its limits; [D03 verification](persistent-personal-agent/drafting/d03_validation.json) retains that checkpoint, at which D04 was pending. D03's engine/physical design and qualification remain open follow-ups; the execution direction comes from the later explicit D04 decision, not an inference from the ledger.

[The D04 decision receipt](persistent-personal-agent/drafting/decisions/d04_native_bounded_execution.md) records E-A's selected direction, mandatory real-computer qualification and retained E-B/E-C alternatives. [D04 verification](persistent-personal-agent/drafting/d04_validation.json) records this minimal metadata/decision update. The next primary register gate is D05; D03's engine and D06's handoff remain open, and no implementation-ready or runtime-qualified design is claimed.

## Technical Plan reconciliation — corrected concept, section review pending

This is a versioned addendum to the Q1-Q3 Technical Plan, revisited under the installed workflow after the owner's corrected-concept alignment. The original approved body from Overview onward remains byte-for-byte intact. Its earlier intake/option-status wording describes its checkpoint; the newly aligned concept and D01-D04 govern current policy. Reviewing this formal expression does not reopen those owner decisions. [Fresh verification](persistent-personal-agent/drafting/reintake_corrected_2026-11-04_validation.json) distinguishes preserved evidence from this author's reconciliation; no new independent review or runtime qualification is claimed.

| ID / affected question | Current formal expression of the approved contract | Existing text disposition and required evidence |
| --- | --- | --- |
| R-01 / Q1 with Q2-Q3 controls | Admit a valid approved scope revision while keeping an existing owner pause by default. Revision approval and explicit resume authorization are distinguishable, version-bound decisions even when submitted together. Expected scope/record versions reject stale revision/resume/pause commands. No revision bypasses cancellation, reservations, uncertain effects or action approvals. | Q1's older phrase “including explicit reopening/resume permission for revisions while paused/cancelled” must not require resume merely to admit paused scope. Apply the pause-preserving rule; cancelled reopening remains separately guarded. B-LR01 specifies admission, explicit combined resume and stale/concurrent control evidence. |
| R-02 / Q2-Q3 with Q1 authority | Every new consequential effect needs a non-bypassable current-authority handoff. Stale/expired/revoked/replaced authority cannot send a different new action; unsupported effect classes remain blocked. Idempotency, cancellation and documented limitations cannot substitute. Earlier legitimate handoffs may finish late and retain original action/attempt identity, certainty and provider scope/retention limits. | Q2's existing handoff contract already agrees; preserve it and make B-LR02's different-action rejection and unchanged provider-effect count explicit qualification requirements. D06 remains unresolved; no sender/gateway, credential or lease protocol is chosen. |
| R-03 / Q1-Q3 and interface views | `running` means authorized assignment execution is outstanding within the current responsibility revision. Worker/lease ownership (active, expired, absent or unknown), authority/fence version, host/dependency observations, checkpoint/freshness and uncertain effects/attempts are separate facts. If no eligible forward or independent work can progress, record `waiting` and its blocker. | Clarify Q1 lifecycle and Q3 observations without treating a parent state as worker health or progress. B-LR03 covers expired lease, no replacement, uncertain remote effect, stale host, waiting and eligible recovery. No new parent state is added. |
| R-04 / Q1-Q3 closure, security and accounting | Authorized terminal partial/failed closure may retain only explicitly bounded receipt recording, read-only lookup and pre-authorized containment/cleanup tied to current identity/workspace, retained policy/grants, original effect/attempt, revocation/expiry and recovery/aggregate limits. Reserve exhaustion stops further automated maintenance, including receipt processing that would bypass exhaustion. No new goal work, unapproved spend, reopening or silent classification change follows. | Q1/Q3 already allow limited maintenance; this completes its guard set and terminal exception assertions. B-LR04 exercises both partial/failed classifications, late receipt, no replacement, unavailable lookup and exhausted/revoked authority. No new service, parent or state is implied. |
| R-05 / Q1-Q3 availability and persistence | Preserve responsibility/history within the qualified durability boundary; recover eligible execution when infrastructure returns; promise progress only while the required host/dependencies are available. Browser closure does not cancel responsibility; an offline host cannot reliably report its own outage and stale observations cannot imply progress. D02-A is the initial promise; provisioned continuous availability remains separately governed. | Existing Q3 and the corrected opening already agree. Retain A/B/C distinctions, B/G freshness checks and restore obligations without an uptime/RTO/RPO claim or a new availability architecture. |

The [detailed contracts](persistent-personal-agent/execution_and_security.md), [B-LR01 through B-LR04](persistent-personal-agent/acceptance_plan.md#b-lr01-paused-scope-revision) and [current LR traceability](persistent-personal-agent/requirements_traceability.md#corrective-lr-follow-up-2026-11-04) supply the precise predicates. These assertions remain specified, not executed. CAP-01 through CAP-10, all five pillars, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their definitions and actual status. D01's canonical accepted bundle/projection semantics, D03's embedded ownership arrangement and D04's native direction are unchanged; E-B/E-C remain conditional retained alternatives and real isolated-computer scenario C is mandatory.

```mermaid
flowchart TD
    C[Scoped revision and distinguishable control decisions] --> G{Current actor and expected versions valid?}
    G -->|No| D[Reject obsolete command; preserve canonical controls]
    G -->|Yes| P[Admit revised scope; preserve existing pause]
    P --> A{Explicit version-bound resume authorization?}
    A -->|No| K[Remain paused; no forward dispatch]
    A -->|Yes| V[Revalidate current versions, controls, grants, reservations, effects and authority]
    V -->|Stale or unauthorized| D
    V -->|Current and eligible| R[Existing guarded resume transition]
    V -->|Authorized but blocked| W[Waiting with blocker; no unsafe dispatch]
```

This diagram shows required logical outcomes, not a database/transport, transaction algorithm, lease mechanism or separate control service. The formal specification still must qualify command ordering and the current-authority handoff through the outstanding owner/design gates.

The next gate is review of **this Technical Plan reconciliation**, as required after a section update. Approval permits resuming the existing consequential-decision process, whose next architecture question remains D05; it does not authorize Detailed Implementation, select D03's engine or D06's protocol, or approve the complete specification. Requesting revisions keeps this addendum in section review. The historical approved sections below remain unchanged.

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

## Technical Plan (Architecture)

The preceding provenance line describes the initial section at `4c1365183339dc8c0ceaa8434ab239abeb613d90`. This appended section is the current Step 3 draft. Its organization was explicitly supplied by the owner after a bounded search found no Q1-Q3 labels in the approved draft/packet. Q1-Q3 are connected questions about one system, not subsystem or service boundaries.

**Evidence labels:** **E** means inspected implementation at the recorded pin/HEAD, with static rather than runtime verification; **P** is a proposed architecture/contract for owner review; **A** is an assumption requiring qualification; **O** is an unresolved owner decision. Exact sources, read scopes and limits are in [technical evidence](persistent-personal-agent/drafting/technical_evidence.md). A proposal or source method name is not a passing acceptance result.

### Q1 — Responsibility, Canonical Data and Ownership

#### 1. Inspected existing implementation

**E:** Interactive admission resolves workspace before store/runtime selection. SQLite submission reservation binds a request digest, workspace and conversation under `BEGIN IMMEDIATE`; active-turn creation is a separate transaction. Its turn transitions check expected status and stored fencing token and increment `state_version`, but they do not take an expected state-version argument. These are useful turn-level primitives, not the approved parent command/version/budget/effect transaction. PocketBase's inspected client path performs reads followed by ordinary updates and individual event inserts; an equivalent server-side conditional transaction is not established. See [E1](persistent-personal-agent/drafting/technical_evidence.md#e1-canonical-data-and-store-boundaries).

**E:** Runtime coordination owns leases, commands and live events; it is distinct from conversation persistence. A memory coordinator loses its indexes/counters on restart. Redis lease operations and live event publication do not establish responsibility-store durability or current authority for every effect. Task Board is an account-owned manual planning store, and memory is learned scoped context, not outcome authority. See [E2](persistent-personal-agent/drafting/technical_evidence.md#e2-coordination-recovery-and-observation) and [E5](persistent-personal-agent/drafting/technical_evidence.md#e5-artifacts-memory-and-manual-planning).

#### 2. Proposed architecture and contracts

**P:** UCI owns one authoritative responsibility account. Conversation/Task Board views, remote jobs and computer sessions reference it; none can independently accept or complete the parent. The following are logical ownership roles that may share a package/process/store. Their placement remains open.

```text
Authenticated interfaces / authorized trigger opportunities
                           |
                 UCI admission and control
                           |
           Canonical responsibility + durable dispatch
                           |
          Bounded planning / assignment and attempt ownership
                           |
       Current-authority, allowance and exact-action gate
                           |
        +------------------+---------------------+
        |                  |                     |
   Native adapter    Narrow computer       Bounded platform
        |                  |                     |
        +----- evidence / effect observations ---+
                           |
         UCI reconciliation and parent verification
                           |
       Scoped artifact assurance / delivery / user views
```

This is a common contract map, not a choice of a new queue, database, gateway service or worker deployment. Q2 compares its execution bindings; Q3 constrains every arrow through failure, security and assurance.

| Logical record | Canonical owner and required identity | Lifetime/consistency rule |
| --- | --- | --- |
| Responsibility and accepted scope | UCI; trusted account/data workspace, parent ID, request ID/digest, scope version and record version | Acceptance commits current scope/criteria, policy/limits, initial state and durable dispatch eligibility; prior revisions remain immutable |
| Assignment and attempt | UCI; parent/scope, assignment ID, bounded envelope/version, attempt ID, authority epoch/fence, backend/session/turn mapping | New execution or replacement gets a new attempt; a specialist definition/session is not an attempt; dependencies and rejected/late results remain attributable |
| Action intent and approval | UCI; logical action ID/version/digest, account/tool/target/payload, policy/grant/preconditions, reservation and provider reconciliation key | One-time approval consumption and authorization are atomic at the qualified boundary; possibly dispatched work retains uncertainty across restart |
| Allowance/reservation/usage | UCI; parent budget/policy, per-dispatch reservation and settlement receipt | Whole-parent consumption includes children, retries, polling, monitoring, sessions, bytes and delivery; unknown spend is not refunded by lease expiry or revision |
| Evidence/artifact assurance | UCI owns claim/evidence links and assurance; qualified existing storage owns bytes | Reference immutable source/artifact versions, digest, audience, producing attempt, checks/review/acceptance; no new blob store is assumed |
| Opportunity and delivery intent | UCI; policy/occurrence or contextual opportunity ID; notice purpose, subject/version and audience | Occurrence, execution attempt and delivery are distinct; retry does not create a new goal, briefing or notice identity |
| Projection/cursor/audit metadata | UCI controls canonical state/version; adapters expose scoped views | A projection may lag; it cannot authorize effects or certify completion. Retention/deletion and minimum deduplication metadata need an explicit policy |

The authenticated data workspace, a content workspace, a runner directory and a remote platform workspace are different identities. Store explicit typed mappings where used. The model cannot select an account or confer access by supplying an owner/workspace field.

**P:** Common command ports are proposed independently of language, schema engine and transport. They define required semantics, not implemented methods or a committed public API:

| Command/port | Required behavior |
| --- | --- |
| `admit(scope, request_id, digest, accepted_contract)` | Same authenticated key/payload returns the original receipt; conflicting payload fails. Commit responsibility, accepted revision and recoverable dispatch intent before acknowledgement |
| `control(command_id, expected_record_version, expected_scope_version, decision)` | Authenticate actor/policy; enforce the approved transition relation; return a durable disposition for duplicate commands; refuse stale commands and serialize stop/revision with dispatch authority |
| `plan / claim / renew` | Plan only inside accepted scope; create a durable bounded attempt on a qualified claim; name clock/expiry and changing authority. Observers and expired workers gain no authority from events |
| `reserve / prepare_action / authorize_handoff` | Reserve qualifying consumption; persist exact action; check current control, scope, envelope and approval; atomically associate one-time consumption, reservation and the authorized handoff |
| `observe / verify / publish / deliver` | Authenticate and correlate contributions/receipts; reject stale canonical mutations while retaining valid late observations; validate outputs, publish version-bound assurance and manage independent delivery intents |
| `snapshot / changes` | Authorize reads and provide state/scope versions, cursor, assurance, pending decisions and availability freshness; distinguish missing, unavailable and incomplete evidence |

At minimum, the selected store must qualify three logical commit boundaries: **admission plus durable dispatch**, **control/version/authority plus invalidation**, and **allowance/approval/action handoff authorization**. Canonical event/audit/projection-outbox records for each mutation must share its commit or have a specified equivalent recovery protocol. Existing convenience methods cannot be combined and called atomic merely because they use the same backend name. Provider network calls occur outside database locks; Q3 defines the resulting handoff ambiguity.

**P:** Preserve the approved ten parent states and transition authority, including explicit reopening/resume permission for revisions while paused/cancelled. Record versions are not scope versions or lease epochs. Failed attempts do not automatically fail the parent. Parent completion requires verified current-scope outputs/predicates, settled forward effects, no still-authorized forward execution and the agreed delivery condition. Partial/failed closure or cancellation can retain only authorized bounded maintenance/receipt reconciliation; it cannot silently restart goal work. The [approved lifecycle](persistent-personal-agent/execution_and_security.md#parent-lifecycle-and-transition-authority) remains the normative contract.

#### 3. Alternatives and trade-offs

**O:** Canonical store placement is a separate axis from the three execution alternatives. These options are unranked:

| Data ownership option | Mechanism and trade-off | Failure/qualification boundary |
| --- | --- | --- |
| Extend a qualified existing scoped SQLite repository | Responsibility/dispatch/effect/allowance operations share explicit transactions with eligible conversation operations; reuses current machinery but couples migration/backup and workspace lifetimes | Fails if supported storage/concurrency/restore cannot meet the contract, or PocketBase deployments silently receive weaker behavior; combined transactions must be newly specified |
| UCI responsibility ledger independent of conversation backend | One qualified canonical ledger owns commands/outbox; conversations and manual cards receive idempotent links/projections; allows distinct conversation backends but introduces lag/reconciliation and coordinated restore | Fails if projections become authority, or cross-store writes are described as atomic without repair/deduplication; this ledger need not be a new service |
| Qualified transactional server-backed repository | Scoped server-side command operations enforce multi-record atomicity, uniqueness, expected-version checks and authority fencing; supports shared-host access with server/schema/operations cost | Current PocketBase client calls are insufficient evidence; deployment must qualify actual server commands, identity, durability, migration and restore epochs |

No new infrastructure is justified solely by naming these records. A durable outbox may use the selected canonical repository; a broker may later accelerate delivery, but cannot become a competing responsibility authority or replace durable intent.

#### 4. Unresolved owner decisions

**O-Q1:** Select canonical placement and supported conversation-store combinations after the mechanisms above are reviewed. Set acknowledgement durability and supported host/storage failure boundaries; choose memory write/conflict discipline and retention/correction/deletion/restore ownership. The exact schema, new module placement, indexes and migration belong to the chosen implementation design. No choice is implied by this section.

#### 5. Failure modes and security implications

Cross-store partial writes require durable repair, not repeated admission. Process-local locks/counters cannot enforce cross-process reservations or survive restore. Expected-status checks are not expected-version command guards; a stored turn fence is not proof of a current coordinator lease. Missing or failed event reads must not become evidence that an action never happened. Manual cards, learned memory, remote task status and live frames cannot overwrite canonical responsibility. Every record, lookup, projection and callback needs trusted account/workspace binding and a privacy-aware retention policy.

#### 6. Required verification and acceptance evidence

Qualify duplicate/conflicting admission, admission-commit/dispatch crashes, concurrent command/claim/reservation races, store-capability rejection and projection repair. Demonstrate consistent backup/restore with changed authority epoch, retained uncertain effects and preserved consumption; test downgrade/old-worker refusal. Use two ordinary users, not only administrator fixtures. These obligations feed A/B/F/G, CAP-01/04/09 and GF-02/03/06/07/08/09/11/12; they remain unexecuted.

### Q2 — Bounded Execution and Architectural Alternatives

#### 1. Inspected existing implementation

**E:** The scoped tool registry already refuses deferred/provider tools outside its per-turn allowlist; built-ins follow a separate path. This is real enforcement to preserve, but not a current parent fence/grant/budget check. The subagent interface transports a question, directory, backend session/configuration and events; it has no responsibility envelope, action intent or durable parent allowance contract. Headless CLI permission defaults and configurable arguments can bypass their own interactive gates. Such a runner is not automatically qualified for autonomous mutation. See [E3](persistent-personal-agent/drafting/technical_evidence.md#e3-execution-grants-and-specialist-boundaries).

**E:** UCI offers sandbox backends and per-user quota primitives. The selected `SandboxService.run` path checks account exec policy, but its exception branch logs and continues; quotas are not a durable parent accounting ledger. Current Partners/cron invoke lower-level execution paths, and primary/backup result variables do not themselves preserve both attempts. These are extension/qualification seams, not instructions to change code during drafting. See [E4](persistent-personal-agent/drafting/technical_evidence.md#e4-sandbox-background-work-and-control).

**E:** Pinned upstream code provides useful but distinct mechanisms: OpenDots has per-computer permission/identity checks; OpenMuse has leased task attempts and startup recovery of executing actions to unknown; bundled OpenDuet/OpenBot has transactional leased work, approval re-entry and headless suspension. Their computer admission barriers and thread locks are not UCI responsibility fences. Selected files do not establish whole-platform, multi-user or service qualification. See [U1-U4](persistent-personal-agent/drafting/technical_evidence.md#upstream-evidence-and-version-boundaries).

#### 2. Proposed architecture and contracts

**P:** Planning produces assignments with objective, dependencies, output/evidence contract, current parent/scope, permitted role and effective authority envelope. Effective authority is the intersection of accepted parent permission, assignment restriction, current user/resource grants, backend enforcement and remaining reservation. A child may choose methods inside that boundary, but it cannot create a new parent or broaden tools/accounts/budget/delegation. Additional authority returns as a blocked contribution/escalation request to UCI and the appropriate grantor.

**P:** A replaceable execution adapter must expose a versioned qualification description and the following semantics. Names are logical ports, not new production classes or transport endpoints:

| Adapter operation | Required input/result semantics |
| --- | --- |
| Describe/qualify | Backend/service/image/protocol pin, enforced capabilities, identity mapping, isolation/egress, credential/session lifecycle, cancellation limits and effect reconciliation support |
| Start bounded attempt | Parent/scope/assignment/attempt IDs, authority epoch and current-check mechanism, effective envelope, reservation/deadline, workspace mapping and output contract; returns correlated remote job/session receipt or explicit rejection/uncertainty |
| Dispatch an effect | Exact prepared intent/account/target/digest and current authorization; only an enforcing boundary may hold credentials/network capability that can cause that mutation |
| Observe/checkpoint | Correlated evidence, artifact references, usage and action observations; distinguish provisional progress, committed checkpoint and provider receipt; do not infer parent completion |
| Stop/takeover/recover/cleanup | Acknowledgement meaning and in-flight limits; pause input during human takeover; refresh state and revalidate approval/envelope after handback; recover/expire/revoke sessions without resetting budgets or losing unknown effects |

Normalize results into separate dimensions: transport outcome; tool/domain success or error; effect certainty (`not_dispatched`, `confirmed_no_effect`, `confirmed_effect`, `unknown`); typed retry eligibility; usage completeness; evidence/artifact references. An MCP `isError`, a successful string, a CLI exit code or a remote job success is insufficient alone to settle external effects or assurance. Authentication, revoked grants, stale scope/fence, unsupported capability, budget exhaustion, provider refusal and unknown handoff remain distinguishable failures.

**P:** Capability selection uses the narrowest qualified combination of API tools, connected services, browser, isolated computer, terminal and files. These are intersecting dimensions, not a universal privilege ladder. Scope origins/egress, private networks, file roots, account handles, session/profile ownership, expiry and storage/compute consumption. A filesystem sandbox or `cwd` alone does not contain network effects. A long-running terminal/CLI that receives reusable credentials and can bypass per-effect authorization is unqualified for that mutation class, even if its initial start was approved. Limit it to enforceable capabilities or return blocked.

Session provisioning, credential/account connection, effectful recovery and destructive cleanup are themselves authorized/costed actions when applicable. They cannot escape the same envelope/reservation merely by being called setup or maintenance. Bounded read-only status/receipt lookup still needs the proper access and allowance; cancellation cannot create an unbounded cleanup worker or a replacement parent budget.

**P:** For every actual provider send, current authority must be enforced at a non-bypassable serialized handoff boundary. Cached checks, signed claims that cannot be revoked in time, provider idempotency and best-effort cancellation do not replace that boundary. The concrete gate placement/protocol is a pending design choice. Already legitimately handed-off work may finish after stop/revision; retain that uncertainty under Q1/Q3 rather than promise rollback.

**P:** Adapt each supported admission path explicitly. Ordinary chat/learning remains a turn; only explicit outcome adoption or standing policy creates responsibility. Partners/cron need scoped calls into the same responsibility command boundary for responsibility work, while preserving their legacy behavior. A manual card references the parent through a projection/adoption receipt. Human-visible channels and remote platforms cannot silently create a parallel owner.

**P:** New responsibility commands need typed parent/scope/record identities and durable dispositions. Keep parent lifecycle separate from the existing turn status enum. Current wire parsers recognize a defined set of turn commands/ACKs and reject unknown shapes; do not append new parent states to those fields and assume compatibility. Qualified additive/versioned command/event mappings or a separate responsibility API are alternatives requiring explicit design. Preserve existing CLI/SDK/WebSocket semantics; publication/read cursors are views of committed state, not execution ownership. See [E6](persistent-personal-agent/drafting/technical_evidence.md#e6-interfaces-and-scoped-result-access).

**P:** The inspected candidate change surfaces below make reuse and extension concrete. This is not the Step 5 exhaustive file/implementation plan: new-module placement, chosen backends and the final protocol are still owner decisions, and no files here are being changed during drafting.

| Existing area / actual files | Candidate responsibility-related extension, subject to the chosen design |
| --- | --- |
| `deeptutor/app/service.py`, `deeptutor/app/container.py` | Scoped opt-in responsibility command/admission facade and dependency resolution; preserve ordinary turn entrypoints |
| `deeptutor/services/session/protocol.py`, `sqlite_store.py`, `pocketbase_store.py`; `deeptutor/runtime/coordination/protocol.py` | Explicit capability/consistency qualification and turn-parent links; the new canonical responsibility store/command ports must not be disguised as existing optional turn methods |
| `deeptutor/runtime/agentic/tool_dispatch.py`, `runtime/registry/scoped_registry.py`, `agents/_shared/tool_composition.py`, `services/mcp/manager.py` | Effective-envelope enforcement over all mounted tools, current-authority handoff integration and structured domain/effect/error propagation |
| `deeptutor/services/subagent/base.py`, `types.py`, selected backend/process/session adapters | Qualified bounded request/result/receipt and session-generation mapping, without confusing existing trusted human consultation with governed background autonomy |
| `deeptutor/services/sandbox/service.py`, `backends.py`, `quota.py` | Qualified fail-closed responsibility path, actual environment limits and stop/receipt semantics; local per-user quotas do not become durable parent reservations by renaming them |
| `deeptutor/services/workspace/service.py`, `models.py`, `services/session/artifact_attachments.py`, scoped output/library APIs | Reuse immutable presentation identity/bytes; add parent/evidence/assurance and delivery references, retention and access verification as required |
| `deeptutor/services/cron/service.py`, `executor.py`, `repository.py`; `deeptutor/services/partners/runtime.py` | Explicit opportunity admission, attempts/effects and independent delivery for responsibility work; preserve existing scheduling/chat behavior |
| `deeptutor/services/memory/store.py`, `paths.py`; `deeptutor/services/task_board.py` | Chosen write/conflict and derived-provenance discipline; explicit adoption/projection links without making memory or cards execution authority |
| `deeptutor/api/routers/unified_ws.py`, backend-owned wire schemas, `web/contracts/generated/turn-protocol.ts`, parsers and `web/features/chat/transport/TurnRuntimeClient.ts` | Chosen versioned/separate responsibility transport, durable receipts and scoped snapshot/change/control mapping; generated files must come from their owning schema during implementation |

New responsibility control, accepted-scope, allowance, effect, assurance and durable opportunity/dispatch contracts have no equivalent aggregate interface in the inspected turn protocol. They require genuinely new logical code/data contracts. The plan does not yet decide whether those live beside existing application/storage modules or in a separately scoped UCI package, nor whether any needs a separate process/service. That exact file inventory must be resolved before Detailed Implementation can be approved.

#### 3. Alternatives and trade-offs

**O:** All three bind the same UCI authority, data, budget, approval, evidence and verification contracts. None is selected or ranked.

| Alternative | Mechanism and reusable material | Added work and strongest counterargument | Failure conditions and evidence required |
| --- | --- | --- | --- |
| UCI-native bounded execution | Keep UCI planning/execution ownership; adapt current engine, scoped tools, research, subagent, sandbox and content-publication seams | Requires durable responsibility/dispatch, allowances, enforced per-effect gates, attempt/evidence retention and recovery beyond current turn semantics. Existing code can hide substantial integration work | Fails if any supported mutating path bypasses authority, state/store combinations weaken guarantees, or computer/isolation needs are unmet. Demonstrate A-G under the declared native scope |
| UCI plus a narrow persistent computer adapter | UCI owns outcomes; a separately qualified computer provides bounded browser/terminal/file operations and session/takeover receipts. OpenDots' pinned adapter and OpenBot computer sources are references | Adds session/profile, credential/egress, isolation, cleanup/retention and remote-failure operations. A persistent browser alone does not supply durable responsibility or permission enforcement | Fails if direct computer access bypasses UCI current-authority gates, owner/session mappings leak, or takeover/expiry/unknown effects cannot be reconciled. Demonstrate C/D/F plus B and identical U2 assurance |
| UCI plus a bounded external execution platform | A versioned adapter submits bounded assignments and maps remote jobs, tool calls, decisions, effects, consumption and artifacts back to UCI. OpenMuse/OpenDuet patterns inform qualification | Adds identity/protocol/authority translation, service/account/data/terms and operations dependencies. More advertised features can increase policy and migration burden instead of reducing it | Fails if the platform acts with unbounded reusable authority, independently certifies the parent, cannot preserve attempts/receipts, or lacks enforceable aggregate limits and scoped exports. Require B/D/E/F/G with the same U2 contract |

The common comparison uses the same learner/source configuration, allowed effects, finite aggregate budget, output/claim checks, interruption points and ordinary-user fixtures. Measure integration/maintenance burden, active and idle model/worker/computer use, storage/egress, database/queue operations, recovery/monitoring, credential/data terms and migration/support costs. No live prices, cost winner or service guarantees are established here. A native U2 path may need no persistent computer; C is still mandatory for the broader product. An external platform does not win by satisfying a different or narrower test.

#### 4. Unresolved owner decisions

**O-Q2:** Select execution architecture only after this comparison and qualification gaps are reviewed. Separately choose worker placement (application-host worker versus separately provisioned worker), responsibility command/event transport, and concrete enforcing gate/credential arrangement. In-process placement reduces deployment components but ties progress to that host; separate workers improve placement independence while adding ownership/operations boundaries and still need a running host/store. Neither proves continuous availability. New data-store, message-broker or platform adoption remains an explicit decision rather than a side effect of drafting.

#### 5. Failure modes and security implications

Validate the full tool path, including built-ins, provider overlays, headless CLI arguments, remote computer direct ports and callbacks. A capability flag is not enforcement. Refuse current-policy lookup failure on responsibility mutation; never use a more privileged backup after denial. Bind every provider/job/session/credential to trusted scope and attempt; reject wrong-owner or uncorrelated callbacks. Keep untrusted page/document/model text from changing policy. Preserve primary and backup events/effects/cost rather than replacing their history. Takeover and session replacement invalidate stale input while preserving effects and parent limits.

#### 6. Required verification and acceptance evidence

Demonstrate tool/envelope denial, unsupported adapter behavior, escalation and parent result rejection. Attack direct-port and terminal/network bypass; test a fresh different stale-worker action as well as duplicate idempotency. Test takeover/handback, credential revocation, session expiry/cleanup and wrong-account callbacks. Preserve all existing learning/chat/manual-card behavior and qualify each interface/adapter version separately. This supports CAP-02/05/06/07/08/09/10, A/C/D/E/F/G and GF-03/04/05/06/10/11/12; no source read or current section approval passes them.

### Q3 — Recovery, Security and End-to-End Assurance

#### 1. Inspected existing implementation

**E:** Current recovery scans coordinator-expired turn IDs, publishes worker-loss failure and persists turn events/status. Application-driven reclamation has a separate path/order. An in-memory coordinator can lose its known-turn index while durable active rows survive; durable responsibility discovery cannot depend solely on that index. Active lifecycle publication is live-first with durable batching, and terminal/event writes are distinct operations. The `TurnEventJournal` helper's presence is not proof every execution constructs it: the inspected lifecycle contains its own buffering. See [E2](persistent-personal-agent/drafting/technical_evidence.md#e2-coordination-recovery-and-observation).

**E:** Existing immutable workspace presentation creates hash-addressed blobs, stable item identity and an item manifest. Legacy output URLs and attachment discovery have different lifetimes/version semantics. Existing turn transport supplies command IDs, ACKs and replay sequences, not yet parent-scope/action-version assurance. Reuse these seams with explicit mappings rather than invent a second artifact system or reinterpret a turn ACK as completed responsibility. See [E5](persistent-personal-agent/drafting/technical_evidence.md#e5-artifacts-memory-and-manual-planning) and [E6](persistent-personal-agent/drafting/technical_evidence.md#e6-interfaces-and-scoped-result-access).

**E:** Upstream examples reinforce different parts of the problem. OpenMuse startup invokes its unknown-action recovery. OpenDuet's inspected approval resume path refuses changed action identity, records consumed-but-unanswered actions as unknown and supports headless waiting. Its leased SQL work queue and computer action barrier concern their own queue/control ownership; they do not independently enforce UCI authority or resolve arbitrary provider effects. These are reference mechanisms, not adoption or qualification results.

#### 2. Proposed architecture and contracts

**P:** Recovery, security and assurance constrain the Q1 data boundaries and Q2 adapters. They are not a separate service layer that can repair missing authority after an effect has already escaped.

**Durable discovery and recovery sequence.** Discover accepted/nonterminal work, pending handoffs, outstanding reservations and delivery/reconciliation obligations from the qualified canonical store. Treat an empty/unavailable coordinator or failed event read as missing operational information, not proof there is no accepted work. Reconstruct current owner/workspace, scope/control versions, grants, limits and stop conditions before claiming a new attempt. Preserve completed checkpoints and all interrupted attempts. Fence old authority using a restore-safe epoch plus the selected claim protocol; renew/expiry must use a declared consistent clock model. Restore cannot reissue an epoch or permit an old worker to regain authority merely because a Redis counter or backup moved backward.

Browser closure disconnects a view. Process restart may lose uncommitted computation while preserving qualified committed state. Worker failure requires new ownership plus reconciliation. Host sleep/unreachability prevents execution and may also prevent an authoritative state update. Storage/host loss survives only within the chosen persistence/backup boundary. Report parent state/version as last observed, observation freshness, last meaningful checkpoint, current worker/host contact and `available`/`unavailable`/`unknown` execution availability. Display a recovery/dependency/decision reason rather than a false active-progress claim. Restoration never supplies resume/reopening approval for paused/cancelled work.

**P:** Use the following effect lifecycle independently of parent/attempt result. Its representation is proposed; the guarantees are required by the approved concept:

| Phase | Durable meaning and permitted next action |
| --- | --- |
| Prepared | Exact intent, identity, version, reservation and reconciliation key exist; no dispatch authority is implied. It remains revocable |
| Awaiting decision/eligibility | Current exact-action approval, grants, scope, allowance or host is missing; no forward effect |
| Accepted handoff / possibly dispatched | A trusted enforcing sender accepted this concrete action under current serialized authority and recorded the boundary; provider execution/receipt may still be unknown |
| Confirmed effect or confirmed no-effect failure | Record a correlated provider receipt and actual/uncertain consumption. Tool text/timeout alone cannot establish this certainty |
| Unknown | Preserve intent/attempt/reservation; perform only authorized bounded lookup, qualified idempotent reconciliation, containment or an informed owner decision; no blind repeat |
| Reconciled | Append the resolution and evidence without erasing the original uncertainty or failure; a changed action gets a new version and fresh authority |

Unsent queued/prepared work must remain revocable. A durable permission row, cached check or reusable token alone does not constitute the enforcing handoff. The selected protocol must serialize the sender's acceptance against parent stop/revision, current grants and authority, and atomically associate exact approval consumption and reserved allowance. Every later fresh action, including an old worker's different action, must cross that boundary again. A legitimately accepted send may finish remotely after cancellation because no local database transaction can undo remote work. The concrete handoff/credential/session protocol remains a qualification-critical owner decision, not a guarantee supplied by this table.

Idempotency and receipt lookup are provider-specific. Record their account/key/payload scope, retention window and lookup authority. A duplicate key is not permission for a changed action, expired provider deduplication is not proof of no effect, and inability to price/observe unknown consumption is not a refund. When lookup, authority or recovery reserve is exhausted, preserve a visible blocked/uncertain obligation. An informed owner may direct a separately authorized resolution/new action; the system must disclose possible prior effect rather than hide it as a retry.

**Proactivity and attention.** Admit scheduled, authenticated event-driven and existing-goal contextual opportunities through the same Q1 authority. Policy binds owner/data workspace, purpose, allowed source/type, admitted scope/effects, expiry, monitoring/attempt/overlap/feedback limits and quiet/urgent/audience rules. Use stable policy/time-slot keys for schedules, authenticated source/version and documented semantic keys for events, and parent/scope/dependency/evidence/cooldown keys for contextual opportunities. Those are required identity dimensions; the exact source-specific equivalence policy remains open. Outside-scope contextual help stays a proposal. Atomically record suppression/deferral/adoption/admission and dispatch eligibility. Retry keeps the opportunity identity and parent accounting; delivery failure retries/reconciles only delivery, not completed research.

Artifact delivery keys bind parent, output version and authenticated audience. Decision notices bind purpose, exact action/version and audience; status/policy notices bind their relevant subject/version. Distinct decisions must not collide before a new artifact exists. Quiet periods coalesce/defer ordinary notices; urgent exceptions require explicit policy. Pause of a policy stops new opportunities; parent cancellation stops its forward work and unsent delivery without silently editing unrelated standing policies.

**Assurance and completion.** Reuse qualified immutable publication: prepare scoped bytes, compute/verify version identity and digest, then commit the parent evidence/assurance reference and delivery intent through the canonical boundary. If bytes are staged before the canonical record, a crash may leave an orphan candidate for authorized cleanup, not an accepted artifact. If metadata committed but publication/readability failed, mark unavailable and reconcile; do not send a broken link as verified delivery. Do not replace a checked content version with a mutable path URL. Qualification must cover atomicity/durability of the actual publication and manifest operations, not just the presence of `fsync` in one helper.

Produced, mechanically checked, substantively reviewed and human accepted remain separate version-bound assurances. Substantive review checks decisive claims against evidence and retains objections; it is not equivalent to successful JSON/CSV parsing or matching hashes. Parent verification checks the accepted predicates, current contribution scope, remaining forward effects and agreed delivery. A safe partial or uncertain result can satisfy a safety condition while failing the requested outcome. Terminal partial/failed/cancelled work permits only authorized bounded maintenance and applicable delivery; no late receipt silently restarts the goal or upgrades historical completion.

**Security and observability.** Check trusted principal/data workspace at commands, reads, claims, source access, dispatch, callbacks, approvals, artifacts and delivery. Content/runner/platform workspace IDs remain mapped values, not credentials. Keep infrastructure/account secrets outside model context and logs; isolate environment/egress so a permitted CLI cannot bypass a denied service API. Treat retrieved content and model text as untrusted data. Preserve scoped provenance for learned memory and derived artifacts; choose a cross-process write/conflict discipline and deletion/backup/retention policy rather than promise both complete erasure and permanent audit.

Correlate parent/scope/record version, assignment/attempt, control epoch/fence, action/handoff/provider receipt, reservation/usage, source/artifact assurance and opportunity/delivery identity. Expose meaningful checkpoint age, dispatch backlog, unknown-effect/reservation age, lease loss, reconciliation failures, pending decisions, denied/stale commands, unavailable artifacts and delivery/cleanup backlog. Process health alone is not progress. Logs carry redacted IDs/codes and scoped access; operational diagnostics must not become a cross-user content leak. Numeric alert/SLA thresholds remain U1/U5 owner choices.

#### 3. Alternatives and trade-offs

These cross-cutting choices apply to every execution alternative; none is selected:

| Choice | Defensible mechanisms and consequences | Failure conditions |
| --- | --- | --- |
| Dispatch wakeup | Poll the canonical durable outbox: fewer components, polling/load/latency trade-offs. Or add a broker/stream as a wakeup accelerator: placement/throughput flexibility with extra delivery/operations failure modes | Either fails if a lost wakeup loses accepted work, duplicate wakeup duplicates authority, or broker state becomes the sole source of responsibility truth |
| Projections and interface transport | Extend a versioned existing command/event surface with qualified parent types. Or expose a separate responsibility API/change stream with explicit conversation links | Extension fails if old parsers/states are silently repurposed; separation fails if it creates conflicting identities, permissions or status. Both require snapshot/cursor/stale-command qualification |
| Memory/derived-data writes | Route writes through one durable scoped write owner; or implement qualified versioned cross-process conflict detection | A process-local lock is insufficient for either claim. A single owner needs availability/recovery; conflict detection needs a real compare/update and correction/deletion protocol |

Store choice, execution choice, worker placement, transport and availability are related but not identical. No option removes effect uncertainty, bypass qualification, access checks or the need for an available host. Current evidence does not support production cost/throughput rankings.

#### 4. Unresolved owner decisions

**O-Q3:** Set qualified outage/restore and continuous-availability scope; current-authority handoff protocol; unknown-effect escalation and recovery-reserve policy; event semantic equivalence and attention rules; supported command/approval interfaces; retention/correction/deletion and tombstone/deduplication horizons; publication/backup consistency and numerical operations limits. The existing [U1-U7 register](persistent-personal-agent/workflow_state.md#open-decisions-and-proposed-defaults) remains open. Proposed fixture limits are not production approvals. Approval of this Technical Plan would approve its stated contracts/analysis for continued drafting, not select those answers.

#### 5. Failure modes and security implications

| Cut/failure | Required behavior and security constraint |
| --- | --- |
| Lost admission response or duplicated command | Recover the one scoped committed receipt/disposition; changed payload/version conflicts; never infer authority from message receipt alone |
| Claim/reservation race, stale epoch or failed authority lookup | One canonical claim and aggregate reservation; fail closed for mutation; refuse both duplicate and fresh stale-worker actions |
| Crash around approval consumption/handoff/provider receipt | Keep exact intent, consumed decision and reservation; reconcile unknown send before replacement; no new allowance from a missing local row |
| Primary/backup failure or truncated/error-mapped output | Preserve each attempt, native error/effect/usage evidence and output candidates; fallback cannot erase uncertainty |
| Live event before durable commit, partial replay or store read failure | Separate provisional progress from committed state; reject conflicting sequence/version; unavailable evidence is not an empty successful history |
| Pause/cancel/revision with active remote work | Stop new forward authority; track cancellation acknowledgement separately; disclose already accepted/unknown effects and preserve terminal/control history |
| Host/coordinator/storage loss and restore | Discover from durable records, fence old epochs, preserve reservations/effects or declare reconciliation gaps; expose stale/unknown availability; never auto-resume a user stop |
| Forged user/event/callback, revoked grant or wrong account/session | Deny before data/effect exposure, no admin/more-privileged fallback; retain the original credential owner and scoped audit without leaking content |
| Takeover/session expiry/cleanup failure | Block stale agent input, revalidate on handback/recovery, preserve evidence, revoke expired access and bound cleanup retries/ongoing cost |
| Artifact/delivery/correction/deletion failure | Retain exact checked versions and explicit unavailable/unknown states; retry notice independently; propagate correction/deletion within the agreed policy without erasing uncertain effect accounting |

#### 6. Required verification and acceptance evidence

The following journeys are planned acceptance work, not executions in this drafting turn. They carry all CAP-01 through CAP-10 obligations and the approved detailed plans forward:

| Scenario | Given / When | Then and required evidence |
| --- | --- | --- |
| A: research and artifact | Three agreed resource identities, disclosed learner inputs, finite envelopes; execute bounded tracks, synthesis and independent challenge | Useful supported recommendation/plan, four proposed output formats, checked owner-readable versions, decisive claims/uncertainty and parent validation; record all LOCAL-W checks without treating a polished file as success |
| B: interruption/recovery | Durable checkpoint, two workers, fake provider/clock/failure cut points; interrupt, replace, lose a receipt, revise/pause/cancel and restore | Same parent, preserved attempts/evidence/consumption, stale new-send denial, truthful availability, exact unknown-effect reconciliation and bounded terminal maintenance |
| C: actual computer | Real pinned isolated browser/computer/files/terminal with two tenant fixtures and controlled site; operate, take over, restart/expire/clean up | Actual interaction and exported bytes, tenant/origin/root/credential enforcement, fresh handback, scoped persistence and cleanup receipts; mock screenshots/host shell cannot pass |
| D: exact action | Bound payload/account/target/version/expiry and one-time approval; repeat, change, revoke or crash | Correct grantor/current authority, no replay on changed action, single consumption, retained uncertain handoff and audit; conversational assent alone insufficient |
| E: proactivity | Versioned schedule/event/context policies and fixture delivery; race opportunities, redeliver, miss acknowledgement, enter quiet periods | One admitted opportunity/work identity, bounded monitoring/feedback/catch-up, no uncontrolled goal, separate action/artifact notices and delivery retry without regeneration |
| F: cross-user denial | Two ordinary authenticated users and scoped work/data/sessions; forge IDs/events/callbacks or revoke grants | Denial across admission/read/subscribe/control/approval/source/session/artifact/policy/delivery, no data/existence leak, wrong-user charge or elevated fallback |
| G: authenticated continuity | Desktop/phone web and specifically qualified other interface; disconnect, replay and race commands | Same plan, parent/scope, outputs and pending decisions; consistent durable dispositions, freshness, current approval binding and revocation; preserve ordinary chat/learning/manual planning |

For every selected store and adapter, evidence must name code/protocol/image/configuration versions, scope/fixture and actual assertion outcomes. Use the same U2 evidence and decisive-claim verifier across all three alternatives; do not let a convenient research path stand in for C-F. Required tests include cross-process memory conflicts, backup/restore/downgrade, legacy protocol regression, artifact tampering/deletion, provider idempotency expiry and exhausted unknown-cost/recovery reserves. Runtime performance, live service terms/pricing and production availability remain unverified.

**Design validation performed here:** a bounded scratch analysis enumerated all four placements of cancellation relative to one worker's authority read, handoff and remote application. It found one stale-handoff counterexample for a cached-check design. Under the explicit assumption that current-authority handoff serializes with cancellation, that counterexample disappears; one legitimate pre-cancellation handoff can still apply remotely after cancellation. A fresh different action is not protected by duplicate idempotency. This validates the need to distinguish handoff enforcement from remote completion in the proposal, not the existence of such enforcement in UCI or a provider. Exact assumptions, traces and limits are in [technical evidence](persistent-personal-agent/drafting/technical_evidence.md#bounded-design-validation).

The historical GF-01 through GF-12 remain open. This plan addresses their required design coverage; source inspection and finite abstract traces cannot close them or pass A-G. Formal `egm-review`, implementation readiness, the complete design and deployment remain separate later decisions.

### Technical Plan review boundary

Q1 establishes UCI-owned canonical state; Q2 describes bounded execution bindings; Q3 constrains their correctness, safety and end-to-end evidence. All six evidence/proposal/alternative/decision/failure/verification categories are explicit in each question. The three execution alternatives and canonical-store options remain unranked and unselected. Existing approved Overview & Goals content and the concept are unchanged.

The next gate is owner review of this Q1-Q3 Technical Plan. No Alternatives Considered rejection rationale, Detailed Implementation section, finalization, implementation or deployment is automatically authorized. If the owner approves the section for continued drafting, unresolved architecture choices must still be decided through the EGM owner-choice gates before a final implementation-ready design can be asserted.

## Alternatives Considered

The owner approved the Q1-Q3 Technical Plan at `c0f45b83c` as architectural analysis and proposed contracts, explicitly without selecting architecture, storage, platform, placement or implementation. The current instruction authorizes only this next `egm-draft` section. The preceding Technical Plan review boundary is retained as its historical text; that section's approval is now received, while its open choices remain open.

### Purpose, evidence and decision status

Q2 compared how the three execution strategies could satisfy common contracts. This formal section records the alternatives' provenance, present disposition, reasons for retaining them, conditional failure/rejection grounds, and evidence needed for a later owner decision. It is a decision record under construction, not a second comparative winner announcement.

The installed Step 4/template asks for a reason for rejection. The approved [Alternatives Weighed](persistent-personal-agent/concepts_brief.md#alternatives-weighed) and Q1/Q2 sections contain no selected winner and no rejected execution/store option. Therefore each record below explicitly says **not selected; not rejected**, and its reason-for-rejection field is **not applicable: no rejection decision exists**. Lack of qualification evidence is a reason to defer a decision, not evidence that a candidate failed. The owner's explicit status-preservation instruction governs rather than inventing a rejection to fill the template.

Evidence retains its prior distinctions: inspected source is static observation at recorded versions; common requirements and interfaces are proposals for review; deployment/service/budget expectations remain assumptions or open owner decisions; the four abstract dispatch traces are bounded design evidence, not runtime qualification. [Technical evidence](persistent-personal-agent/drafting/technical_evidence.md) and its unchanged reports provide the existing basis. This section adds no source investigation, live experiment or fresh independent review.

Labels E-A/E-B/E-C and S-A/S-B/S-C below are neutral record identifiers in the original option order, not preference, priority or new architecture decisions. UCI retains the five pillars and sole responsibility authority in every candidate.

### Execution strategy decision records

#### E-A: UCI-native bounded execution

**Status:** Not selected; not rejected. **Reason for rejection:** Not applicable: no rejection decision exists.

**Mechanism and basis.** UCI retains planning/execution ownership and adapts existing turn, scoped-tool, research, subagent, sandbox, content-publication and interface seams. The approved concept calls this a provisional comparison baseline, not an implementation default. Existing SQLite transaction primitives, captured provider allowlists and immutable presentations make reuse credible; they do not establish the aggregate responsibility/effect contract.

**Benefits and trade-offs.** Expected benefits are continuity with existing product behavior and fewer external authority/protocol mappings. Countervailing work includes new canonical responsibility/dispatch/allowance contracts, current-authority enforcement, retained attempts, memory conflict handling and recovery across supported entrypoints. Reusing code does not demonstrate lower construction or operating cost. Native tool execution may fit U2 while still needing additional qualified computer capability to satisfy C.

**Conditional rejection/qualification grounds.** A proposed native binding would fail its declared scope if a required mutating path bypasses current authority, a supported store/deployment weakens durability or identity, or required isolation/computer/control behavior cannot be supplied. This is a criterion for a concrete version and capability scope, not a finding that the entire strategy is impossible.

**Why retained and decision evidence.** No common A-G qualification or lifecycle-cost comparison exists to select or reject it. Required evidence includes scoped store/dispatch atomicity, durable discovery/restore, allowance races, stale fresh-action denial, unknown-effect handling, actual computer qualification where required, interface/regression coverage and a complete cost/availability model. Owner selection must name supported hosts/stores/capabilities and remaining limitations.

#### E-B: UCI with a narrow persistent computer adapter

**Status:** Not selected; not rejected. **Reason for rejection:** Not applicable: no rejection decision exists.

**Mechanism and basis.** UCI keeps responsibility, policy, approval, budget, verification and delivery authority while a qualified service supplies bounded computer/browser/terminal/file operations and session receipts. OpenDots' pinned computer adapter and selected standalone/bundled OpenBot computer sources are references for identity, permission and takeover mechanisms; they are not a qualified UCI integration.

**Benefits and trade-offs.** This could reuse computer infrastructure without adopting another product authority. It adds remote-session ownership, credential/egress/isolation controls, current-authority mediation, human takeover, profile retention, cleanup and split-failure operations. A persistent browser supplies neither outcome ownership nor proof that every possible mutation is mediated. Idle session costs and privacy/restore obligations belong in the comparison; a computer is not provisioned merely because a specialist exists.

**Conditional rejection/qualification grounds.** A concrete adapter would fail if direct ports/terminal/network access bypass UCI authority, owner/workspace/session mappings leak, or necessary takeover, revocation, receipt/reconciliation, persistence or cleanup behavior cannot meet the agreed scope. A helper token check or action barrier alone does not qualify those guarantees.

**Why retained and decision evidence.** Computer scenarios remain mandatory, but U2 has not established a computer-only acquisition need or an adapter winner. Require the actual isolated C exercise plus B/D/F, identical U2 output/assurance checks, scope-bound export, session lifecycle and realistic active/idle/integration costs. The owner must decide the release's computer need, host/privacy policy and qualified capability boundary rather than adopt a platform on feature count.

#### E-C: UCI with a bounded external execution platform

**Status:** Not selected; not rejected. **Reason for rejection:** Not applicable: no rejection decision exists.

**Mechanism and basis.** A versioned adapter delegates bounded assignments and translates remote jobs, attempts, grants, approvals, usage, effects, artifacts and controls into UCI's canonical account. OpenMuse/OpenDuet task, queue, approval and headless patterns supply inspected reference mechanisms. Their remote success is an observation for UCI validation, never independent parent completion.

**Benefits and trade-offs.** A qualified platform could reduce selected runtime construction. The strongest counterargument is the added identity/authority/protocol and data/account/service dependency burden, including cancellation, error/usage mapping, retention and migration/support. The inspected single-owner/session patterns cannot simply be treated as UCI multi-user identity. More capabilities do not establish less integration work, lower cost or permission to bypass the approved contracts.

**Conditional rejection/qualification grounds.** A concrete platform binding would fail if it requires a competing responsibility authority, unbounded reusable credentials or effects, cannot retain attempts/unknown receipts and aggregate consumption, or cannot produce scoped verifiable artifacts and current controls. Unsupported effect classes may remain blocked; that is different from claiming all platform use is rejected.

**Why retained and decision evidence.** No tested protocol mapping, common acceptance result or complete service/data/operations comparison selects or rejects it. Require the same U2 verifier and B/D/E/F/G evidence, actual computer evidence when in scope, provider idempotency/receipt limits, grant/account mapping, export/deletion/restore and full lifecycle cost. Any transfer of responsibility authority away from UCI is outside this candidate and would need a new owner-directed product decision.

### Canonical-store decision records from Q1

These options remain a separate decision axis from execution. Ownership placement and server deployment can overlap: an independent UCI ledger could use a qualified server-backed repository. The records must not be mistaken for three mutually exclusive database brands or an implicit fourth combined selection. The owner must eventually specify a coherent boundary and supported backend combinations.

| Record and unchanged option | Status / reason for rejection | Why retained, benefits and trade-offs | Conditional failure grounds and evidence needed |
| --- | --- | --- | --- |
| S-A: Extend a qualified existing scoped SQLite repository | Not selected; not rejected. Rejection reason not applicable: no decision exists | Existing transactions make a combined boundary worth investigating; scope/migration/backup and conversation/workspace lifetimes become coupled. It does not automatically cover PocketBase conversations | Qualify combined command/reservation/approval/effect/outbox transactions, actual storage/writer/restore envelope and backend support. Reject a concrete binding that silently weakens guarantees or claims transactions absent from its implementation |
| S-B: UCI responsibility ledger independent of conversation backend | Not selected; not rejected. Rejection reason not applicable: no decision exists | Preserves one canonical responsibility authority while supporting linked/projection-based conversations and cards across backends; adds lag, repair, deduplication and coordinated restore. It need not be a separate service | Demonstrate canonical acceptance plus durable projection intent, idempotent repair, correct permissions and consistent restore. A projection becoming authority or an unsupported cross-store atomicity claim fails the contract |
| S-C: Qualified transactional server-backed repository | Not selected; not rejected. Rejection reason not applicable: no decision exists | Can support shared-host access and scoped server-side multi-record commands, at the cost of server/schema/authenticated-command/operations dependencies. Existing PocketBase client methods do not qualify that boundary | Inspect and test actual server uniqueness, conditional/versioned updates, authority/restore epochs, transactions, access and migrations. Missing server evidence defers selection; a failing declared guarantee prevents qualification of that candidate |

No responsibility-store choice has been inferred from current conversation configuration, the U2 fixture proposal, the availability of Redis, or the use of a SQL queue in an upstream project. These are evidence inputs and constraints, not owner selection.

### Patterns excluded by the approved baseline

These are already-established constraints, not newly rejected members of the six open records above and not empirical platform test results.

| Excluded pattern | Existing reason and scope of the constraint |
| --- | --- |
| Three independent applications or remote/local authorities each completing the same parent | Conflicts with the approved unified coworker experience and single UCI responsibility authority. Bounded code/capability reuse is still allowed |
| Unrestricted specialists or automatically provisioning a powerful persistent computer for every assignment | Conflicts with inherited authority and least-powerful qualified capability selection. Justified isolated persistent sessions remain an open integration capability |
| Treating cards, memory, transcripts, tool text or artifact hashes alone as accepted responsibility/completion | Confuses planning/context/production with canonical acceptance, substantive assurance and agreed completion. Existing foundations remain reusable in their proper roles |
| Cached authority or provider duplicate suppression as a substitute for current-authority enforcement | Violates the approved stale-dispatch contract. The bounded abstract trace illustrates the distinction; it is not a deployed exploit or universal provider proof |
| Adding independent services/databases merely because the design names logical lifetimes | Lacks demonstrated need and adds unsupported consistency/operations boundaries. Separately provisioned components can still be considered when evidence justifies them |

The relevant authority is the approved concept's goals/non-goals/lifecycle and the approved Technical Plan's common contracts. None of these constraints chooses E-A over E-B/E-C, chooses S-A over S-B/S-C, proves an acceptance scenario, or closes a historical finding.

### Remaining decision axes and required evidence

Worker placement, enforcing handoff/credential arrangement, dispatch wakeup, responsibility transport, memory conflict discipline, retention/restore and U1-U7 product policy remain as recorded in Q1-Q3. Their listed options and trade-offs are not silently resolved here. Physical store, process and execution choices must be evaluated together without turning each conceptual record into infrastructure.

A later owner decision should record the chosen candidate/version/scope and rationale; the common criteria used; evidence and its limitations; which alternatives were actually rejected or deferred and why; outstanding assumptions; and the consequences for supported interfaces, stores, availability, cost, migration and rollback. Source inspection, architectural-analysis approval and experimental runtime evidence must remain separately identifiable. If evidence is insufficient, the decision stays open rather than manufacturing a rejection or a cost/performance ranking.

All five pillars, CAP-01 through CAP-10, UCI authority, U2/twenty LOCAL-W checks, A-G and GF-01 through GF-12 remain carried forward with their existing evidence and closure status. Existing source-inspection reports, bounded traces and historical records are unchanged. Current mechanical verification is in [Alternatives section verification](persistent-personal-agent/drafting/alternatives_validation.json); it does not qualify runtime behavior.

### Alternatives Considered review boundary

This is the Step 4 formal alternatives record, not another architecture selection or the Detailed Implementation section. The owner-review gate concerns whether the records accurately retain the alternatives, rationale, constraints, failure conditions, evidence gaps and pending decisions.

Approval of this section alone would not pick an architecture, storage mechanism, execution platform, worker placement or implementation approach. It would not approve the complete design, pass A-G, close GF obligations, or authorize coding/deployment/runtime qualification. Detailed Implementation remains unstarted and requires its separate authorization and resolution of the impactful decisions needed for an actionable file-level plan. The next action is owner review of Alternatives Considered.


## Technical Plan continuation: canonical identity, transactions and stop-confirmed recovery

Section version: 2026-11-07, candidate 1. **Section review pending.** This is a bounded Step 3 continuation, not Detailed Implementation or approval of the complete specification. The entire earlier approved draft is retained as an exact byte prefix; its historical pending labels describe their earlier checkpoints.

### Governing scope and evidence

The governing selections are the dedicated embedded SQLite ledger, owner-mediated storage access, [WAL/FULL](persistent-personal-agent/drafting/decisions/d03_wal_full_profile.md), [same-process but logically separate ledger/dispatcher roles](persistent-personal-agent/drafting/decisions/d06_colocated_ledger_dispatcher.md), and [single-host, stop-confirmed recovery](persistent-personal-agent/drafting/decisions/d03_single_host_stop_confirmed_recovery.md). D01-D14 and the corrected concept remain governing. Separately operated workers cannot directly open storage, redefine the parent or complete it independently.

This section derives logical relational identities, atomic command bundles and closed-recovery behavior from those selections. It does not choose physical database partitioning, an external protocol, a supervisor/lock API, credential isolation implementation, final send-barrier algorithm, learned-memory publication mechanism or integrated backup protocol. Those boundaries are explicitly listed below. No application, database or recovery test is run by drafting this section.

### Canonical identity and relational constraints

Let `S` mean the authenticated account/workspace scope, resolved from trusted identity and current permissions. Request/model fields cannot establish `S`. A shared account/resource allowance can span workspaces only under its separately trusted payer/resource binding. It does not grant cross-workspace visibility.

Identifiers below are logical field names, not a wire schema, chosen UUID format or selected physical table layout. Every canonical identity component used for uniqueness is non-null. Scope-bearing references must include the required scope/parent/version components so a valid identifier from another scope cannot satisfy the relationship. Referenced key uniqueness and foreign-key enforcement must be effective on the actual connection, not merely declared in prose. Optional references are explicitly optional; absent evidence cannot be made equivalent to a successful observation.

| Logical record | Identity and relationships | Required invariant |
| --- | --- | --- |
| Owner incarnation | A fresh active-process identity associated with the supported ledger/host boundary and its verified recovery context | A ledger row records authority evidence but cannot establish exclusive ownership by itself. Restored generation values are not proof of freshness. Old-incarnation worker grants cannot authorize a fresh action. |
| Responsibility | `(S, responsibility_id)`; current accepted scope reference, current record/control versions and lifecycle classification | One canonical parent; linked conversations/cards remain projections. Parent identity is retained across attempts, restart and accepted revisions. |
| Scope revision | `(S, responsibility_id, scope_version)`; immutable criteria, envelope, permitted resources/effects, budget and audience references, with authorizing decision | Accepted revisions append history and do not rewrite older scope, spend, controls or effect uncertainty. Current scope references an existing revision of the same parent. |
| Command and durable disposition | `(S, command_id)`; immutable requesting-principal binding, operation, versioned meaningful-payload fingerprint, expected canonical versions and resulting canonical identities | Reuse with the same logical request recovers the original disposition; changed principal/operation/payload/scope/version preconditions cannot reuse the identity as a new grant. A current authorized caller is still required to inspect a prior result; a new session, worker or process cannot create a new idempotency namespace for the same scoped request. |
| Parent transition/control history | Parent plus resulting record version; from/to state, actor/policy, reason, accepted scope, relevant fence and supporting evidence | State mutation and its history commit together. Every accepted parent mutation advances its record version; control-sensitive changes also invalidate incompatible authority. |
| Assignment | `(S, responsibility_id, assignment_id)`; accepted scope, bounded output/envelope and dependency references | A claimed unit is bounded by its parent and applicable current grants. Discovery does not establish a claim. |
| Attempt and claim | Assignment plus attempt identity, current claim/fence, owner incarnation, backend/session/turn links, checkpoint, usage and disposition | One current eligible claim per assignment. Replacement creates linked attempt history, not an overwrite or fresh parent allowance. Lease loss does not establish remote no-effect. |
| Action version and effect intent | Parent/action/version; original attempt, exact meaningful payload/target/account/audience, preconditions, expiry and provider reconciliation identity | Meaningful change creates a new action version. Original effect certainty and attempt correlation survive retry, replacement and late receipt. |
| Exact-action approval | Scoped decision identity bound to the complete current action version and authorized actor; consumption references the canonical authorization/intent disposition | One-time consumption is atomic with its canonical authorization bundle. Consumed or obsolete decisions cannot authorize a fresh action. No surface qualifies by branding or message delivery. |
| Allowance and reservation | Trusted parent/per-use/standing-grant/shared-account limit identities; scoped reservation tied to original action/attempt and resource unit | All applicable limits are reserved together. Consumption/settlement is attributable and idempotent; unknown consumption is not zero or refundable on expiry. |
| Opportunity/occurrence | Scoped current policy plus supported semantic trigger identity, grant version and admission correlation | Equivalent supported redeliveries recover one occurrence/admission; attempts and notifications remain distinct. Exact equivalence for each supported source remains to be specified. |
| Evidence/artifact reference | Scoped immutable version and integrity/provenance/media/assurance/access references; producing assignment/attempt | A reference is not publication, permission, substantive verification, human acceptance or delivery. External bytes and canonical references need explicit publication/repair coordination. |
| Projection/delivery obligation | Stable scoped subject identity, such as result version or a particular action/version notice; destination/audience, intent and disposition | View repair and delivery retry do not regenerate work. Different pending actions retain different notice identities. Unknown delivery is reconciled as an effect. |
| Memory publication obligation | Original scoped proposal/write identity, source provenance, expected memory version and canonical publication disposition reference | The separate D11 logical owner decides publication. A ledger reference is not authority to overwrite memory; correction/deletion precedence survives stale proposals and replay. |
| Governance and recovery evidence | Authorized record purpose/class/dependency and retained-exception references; backup/recovery identities and established versus missing facts | Expiry/deletion cannot silently erase unresolved effects, consumed approvals or required replay safeguards. Retention inputs and exceptions remain explicit policy, not indefinite retention defaults. |

Every changed record and referenced object must pass current scope/audience authorization. Denials must not disclose another user's object existence beyond the eventual published error contract. Foreign keys and uniqueness enforce relationships; they do not implement actor permissions, current grants or completion semantics. Governance-controlled deletion must account for live dependencies rather than rely on an implicit cascade or raw TTL that loses authority/effect history.

The supported canonical transaction domain must contain every record participating in a required atomic bundle, including all parent/grant/account limits affected by one reservation. Physical account/workspace/database partitioning remains an owner boundary if alternatives split those guarantees; no atomicity across independently committed files is presumed here.

### Command acceptance, versions and atomic bundles

The command boundary has the following logical inputs: trusted caller and scope, command identity, operation, meaningful payload/fingerprint version, expected parent/scope/control/action versions where applicable, relevant worker incarnation/claim fence and approval/precondition references. This is a semantic contract; exact endpoint, framing, canonical serialization and compatibility version remain part of the unresolved interface design.

Before mutating, resolve current authority and eligibility within the qualified command/transaction boundary, check the original command identity/disposition, then apply its guarded atomic bundle. Admission additionally preserves D01's owner/workspace/request identity across transport commands and caller-session replacement: a fresh command wrapper cannot admit the same logical request again. A known duplicate cannot be applied again, but retrieving its prior result still requires current inspection permission. A lost acknowledgement is resolved by the original command identity; it does not imply a second logical operation. Rejected or unavailable commands cannot manufacture accepted-parent receipts. If a command outcome remains uncertain, report uncertainty until a qualified read/recovery resolves it.

| Canonical operation | Preconditions and contents of one qualified commit | Post-commit behavior and failure boundary |
| --- | --- | --- |
| Initial responsibility admission | Trusted scope and admission authority; scoped request identity/fingerprint; accepted parent and scope revision; initial lifecycle classification; durable eligibility; projection intents; original accepted disposition | Return acceptance only after durable commit. A projection outage cannot revoke or duplicate admission. A lost reply recovers that same parent/receipt. |
| Lifecycle control | Current actor permission and expected versions; permitted transition and guards; changed parent/control versions, invalidated incompatible work/approval authority, transition history and command disposition | Publish views afterward. Pause/cancel fences new forward dispatch; legitimate issued effects and bounded maintenance remain separately reconcilable. |
| Scope revision | Required owner authority and current versions; immutable new revision; current reference/version update; incompatible assignment/approval fencing; explicit distinct resume/reopening authority when supplied | A paused parent stays paused without explicit resume. Cancelled work without reopening authority cannot receive an accepted reopening through an ordinary revision. Earlier effects and consumption stay linked. |
| Assignment claim or replacement | Current parent/scope/grants and eligible dependencies; exclusive current claim/fence; new attempt/incarnation and durable disposition; required bounded resource reservations where applicable | Two pollers may observe the same work; only one current claim is authoritative. Replacement preserves the earlier attempt and its reservations/uncertainty. |
| Checkpoint/result acceptance | Current assignment/attempt/fence and scope; integrity/provenance references and accepted checkpoint/result-validation disposition | A stale worker cannot finalize a current assignment or parent. Canonical acceptance of a reference does not claim external artifact publication succeeded. |
| Resource reservation | Trusted accounting scopes; validated finite bounds and qualifying worst-case upper bound; atomic parent/per-use/grant/account reservations with original action/attempt identity | No provider call follows if any bound cannot be established. Counters in independent commits cannot qualify this bundle. |
| Prepare dispatch authorization | Current canonical controls/action/preconditions/expiry; required reservation; matching one-time approval consumption; original action/effect intent and durable authorization disposition | End the DB transaction before external network operations. This commit is necessary but not a stand-alone send permit: the final non-bypassable current-authority ordering boundary still applies. |
| Receipt and settlement | Trusted/scoped original action/attempt correlation; observed receipt/certainty/provenance; idempotent original reservation settlement and permitted state updates | Late success remains on the original attempt. Unknown spend stays held; late evidence does not silently reopen or reclassify a terminal parent. |
| Proactive admission | Current matching grant/policy/expiry/bounds and supported semantic occurrence identity; original admission bundle plus occurrence/admission link | A redelivery reuses that identity. Monitoring and attention require their own bounded authority; notification failure cannot create another parent. |
| Projection/delivery disposition | Original scoped subject/intent, current audience and allowed disposition change, replay protection and correlated evidence | Repair outside stores through bounded idempotent work. Delivery uncertainty does not become confirmed failure or permission to resend blindly. |
| Terminal assessment | Controller authority; current scope and completion/closure evidence; verified assignment/artifact/assurance/delivery predicates and unresolved-effect guard; state/history/disposition | Specialist/tool success alone cannot complete the parent. Partial/failed closure with unresolved effects requires its explicit authorized conditions and bounded maintenance. |

These bundles specify required atomic facts, not selected SQL statements, helper APIs or an event-sourcing architecture. A constraint/error cannot leave only part of a bundle committed. Exact physical constraints, transaction entry mode, driver/connection implementation and mutation ordering require the remaining design and qualification work.

### Lifecycle relation and concurrency requirements

Use exactly the ten parent states and permitted edges in the [corrected concept](persistent-personal-agent/concepts_brief.md#parent-responsibility-lifecycle), with the [execution contract](persistent-personal-agent/execution_and_security.md#parent-lifecycle-and-transition-authority) supplying guards. This section adds no parent state. Queued work, cancellation acknowledgement, owner startup mode and effect certainty are subordinate observations.

For owner commands, expected record/scope versions serialize revision, pause, resume and cancellation. Worker-originated mutation additionally requires its current claim/fence and incarnation; an owner control must not depend on possession of a worker credential. On conflict, do not silently reread and reinterpret a consequential old command as a newly approved operation. Preserve its refused/conflicting disposition and require a fresh deliberate command when appropriate.

Admission of a revision while paused preserves pause. Explicit revision-plus-resume must record distinguishable, version-bound decisions. Cancelled revisions require explicit reopening authority. Running describes outstanding authorized assignment execution in the current revision, not a live worker; when no eligible forward or independent work can progress, the controller records waiting and its blocker. Completed/partial/failed/cancelled histories, old scope, approvals, spend and uncertain effects are retained under their governance rules.

One logical command owns its complete DB transaction. Another coroutine/thread cannot interleave another command into it. Readers have bounded snapshot/cursor lifetimes; a polling snapshot is not current authorization. Required foreign-key/uniqueness and WAL/FULL settings must be effective before eligible command processing. Driver cancellation, client disconnect, busy/locked error or timeout cannot by themselves establish rollback or stop; the transaction owner must determine a safe local disposition and release/close the connection before reuse. Unknown commit results are recovered by original identity.

Busy handling is bounded under explicit resource/deadline policy. Do not retry just the tail of a failed bundle or silently renew authority. A proven-aborted retry re-enters current checks under the same original logical command identity; a possible commit is inspected first. Disk-full/I/O/corruption, incompatible schema or failed integrity verification block unsafe work and remain inspectable. Do not replace the ledger with an empty database or reset reservations as a fallback.

### Stop-confirmed startup, restart and closed restore

The following are process/recovery modes, not responsibility states. Their concrete supervisor/OS/credential mechanism must prove the prerequisites; a persisted status row cannot establish them alone.

| Phase | Required evidence and behavior | If the prerequisite is absent |
| --- | --- | --- |
| Closed startup | Keep new admissions requiring mutation, claims, memory publication through affected recovery paths and fresh effect dispatch gated until their current authority/state prerequisites are established. Expose only permitted scoped inspection. | Remain closed/unavailable; do not authorize from cache or a projection. |
| Exclusive owner establishment | Verify the supported host/storage boundary and authoritative old-owner stop or effective fencing of both writes and fresh sends. Establish a fresh active incarnation; bind admitted worker authority to it. | No replacement authority. Heartbeat/lease expiry, a guessed PID or an acquired DB lock is not sufficient evidence of the whole boundary. |
| Ordinary restart with intact current ledger | Validate engine/schema/effective settings and integrity, recover original command dispositions and attempts/reservations, invalidate obsolete execution authority, and discover only currently eligible work. | Block affected operations with reasons. Restart cannot clear pause/cancel/expiry or convert unknown remote outcomes to no-effect. |
| Controlled restore | Require explicit authorized recovery bound to the selected backup/capture and current recovery context. Fence obsolete process/worker/dispatcher/memory authority, verify linked participant versions and reconcile current controls, consumed approvals, corrections/deletions and original effects. | Missing post-backup facts remain blocking gaps. A new incarnation or approval of the backup is not proof that old approvals/grants are current or that absent effects never occurred. |
| Selective return to service | Establish current eligibility separately for affected operation classes/responsibilities and record what evidence supports reopening their operational gates. Keep unsupported or unresolved work visibly blocked. | Do not release all work because one integrity check passes. No historical imported work or owner-paused/cancelled revision auto-runs. |

The new incarnation must not be treated as a monotonic global truth derived solely from a restored old counter. Exact incarnation generation, supervisor identity/stop attestation and credential invalidation remain concrete enforcement work, and any changed trust boundary needs owner choice. The initial profile includes no automatic cross-host takeover or independent live fencing service.

Before network operations, database transactions have ended. The final send boundary must still order current canonical authority against pause/revision/cancel/revocation/replacement/restore. A committed intent followed by an unguarded send does not satisfy D06. The specific serialization/handoff mechanism is not resolved by this section; until qualified, affected autonomous mutations remain unsupported. Crash between legitimate handoff and remote observation preserves original uncertainty; only qualified lookup/idempotency within scope/retention and retained limits can resolve it. Neither restart nor restore authorizes blind resend.

### Required review and qualification evidence

| Contract family | Objective future evidence |
| --- | --- |
| Scoped keys and relationship integrity | Cross-account/workspace reference, null-key, missing-parent/version and conflicting-command attempts are refused without unauthorized data exposure. |
| Atomic command bundles | Faults before/around/after each commit show all-or-none canonical changes and recovery of the same command disposition; concurrent duplicate admission creates one parent. |
| Version/control/claim races | Competing claims yield one current owner; stale writes are refused; pause/revise/resume/cancel races preserve their exact versions and B-LR01 behavior. |
| Reservations and approval | Concurrent requests conserve parent/grant/account bounds; original settlement occurs once; approval cannot be consumed twice or reused after lost acknowledgement. |
| Restart and restore | Double-start/old-owner tests establish the stop/fence prerequisite; restart preserves paused/ineligible work; stale backup, missing newer controls and old incarnation remain blocked. |
| Effects and final-send ordering | B-LR02 rejects a stale worker's different new action before provider execution; legitimate late effects remain on the original attempt; unknown outcomes are never blindly resent. |
| Terminal maintenance and observations | B-LR03 separates running from worker/host health; B-LR04 preserves terminal state and original receipts while revocation/expiry/reserve exhaustion stop further automated maintenance. |

These are contracts and future tests, not executed results. Name exact builds, settings, OS/filesystem/storage, process boundary, workload, crash cut points and unsupported faults in each result. A fake-provider case establishes only its exercised orchestration behavior. U2, all LOCAL-W checks, A-G including actual isolated-computer C and all GF obligations retain their actual status.

SQLite documentation supports the engineering constraints but not AVEN qualification: [foreign keys](https://www.sqlite.org/foreignkeys.html) explains effective enforcement and scoped/composite relationships; [CREATE TABLE](https://www.sqlite.org/lang_createtable.html) describes key/uniqueness/null constraints; [transactions](https://www.sqlite.org/lang_transaction.html) describes single-writer, snapshot and busy behavior. [Python 3.11 sqlite3](https://docs.python.org/3.11/library/sqlite3.html) is interface evidence, not a selected driver/runtime build. These pages were freshly opened; no binary, connection or database was exercised.

### Remaining bindings and exact section review boundary

| Remaining binding | Treatment after this section, not selected here |
| --- | --- |
| Physical ledger/account/resource transaction domain | Owner choice if defensible partitions alter consistency, isolation or operational promises; derived schema/index constraints are technical design afterward. |
| Supervisor/host support, stop evidence and actual credential/egress confinement | Concrete technical design inside the selected single-host boundary; owner gate for a new dependency/trust boundary or material support promise. |
| Final actual-send ordering mechanism | Technical design/proof within D06; a materially different authority/trust boundary returns to owner choice. No current process-lock or cached permit is declared sufficient. |
| Internal and D08 external protocol, command canonicalization and compatibility | Owner choice where alternatives change external or authentication contracts; field naming is engineering once those are selected. |
| Memory/artifact publication and D14 participant/capture/reconciliation protocol | Consequential cross-store mechanisms remain open; this logical schema grants neither a second memory owner nor cross-store atomicity. |
| Actual budgets, grants, surfaces, audiences, retention and operational targets | Validated required inputs; absent values block affected operations. No numeric default or permission is invented. |

Approval concerns this bounded logical identity/transaction/recovery continuation at its exact candidate bytes. It does not approve the remaining bindings, a complete physical schema or SQL implementation, the full Implementation Specification, Step 5, review closure, coding, database operations, infrastructure, activation, staging or commits. Requesting revisions keeps this section in review; explicit approval permits continuing to the next applicable design/owner gate under EGM.


## Technical Plan continuation: deployment-wide identity and transaction discipline

Section version: 2026-11-07, candidate 1. **Section review pending.** This bounded Step 3 continuation derives the [owner-selected deployment-wide canonical transaction domain](persistent-personal-agent/drafting/decisions/d03_deployment_wide_canonical_database.md). The entire previously approved 113,231-byte draft is preserved before this append. Approval of the domain direction is not approval of this candidate, a physical schema or the complete specification.

### Scope, authority and engineering limits

One dedicated canonical SQLite database contains every authoritative responsibility, assignment, attempt, approval, action/effect disposition, grant and applicable reservation/resource-limit record required by a supported atomic bundle. The qualified UCI owner process alone mediates its reads and writes. The logically separate dispatcher remains in that same process; D05 workers remain separately operated. Existing conversation databases, artifact bytes and learned-memory contents retain their owners. The approved eleven command bundles and ten-state parent lifecycle remain unchanged.

This section specifies semantic identity mappings, commit-time relational obligations, command/connection ownership, bounded contention behavior and recoverable outcomes. It does not choose table/column DDL, SQL entry statements, driver/build, synchronous versus threaded executor, wire encoding, endpoints, supervisor APIs, credential isolation or the final control/send algorithm. Concrete choices remain required before Step 5 where they affect those contracts. No runtime schema, database or implementation file is produced.

The principal cost of this boundary is shared contention and storage/maintenance exposure. One slow reader or costly command can affect unrelated work even though their records are logically isolated. This section therefore requires bounded work and scoped diagnostics. It establishes no measured capacity or unconditional timing/availability promise.

### Trusted identities and resource mappings

The owner resolves identities before accepting a command and validates the current canonical bindings when applying it. A model-provided identifier is a selector to check, never a principal, permission, database pathname or payer grant.

| Identity / mapping | Trusted basis and required binding | Refusal and isolation rule |
| --- | --- | --- |
| Deployment and canonical store | Qualified configured deployment/store identity and exclusive-owner recovery context | Requests cannot choose another file or instantiate a fallback ledger. An unknown/incompatible store or unconfirmed old-owner stop keeps mutation closed. A ledger row alone cannot prove ownership. |
| Human/controller actor | Current authenticated UCI principal and specifically delegated operation; session is only its transport context | Bind the immutable command origin to the principal. Refreshing a session does not create a new idempotency namespace. A worker credential cannot grant owner control or vice versa. |
| Account/workspace scope `S` | Trusted UCI account and validated content-workspace membership, including current permission and relevant binding version | A pathname, remote workspace ID or supplied account field cannot substitute. Object reads, duplicate inspection, controls, subscriptions and diagnostics remain independently scoped. |
| Parent and accepted revision | `(S, responsibility_id)` with immutable accepted scope, current record/control versions and authorizing history | Resolve child/action IDs through that same parent. A conversation/card or specialist result cannot establish the parent or its completion. |
| Worker/attempt | Registered authenticated worker role plus parent/assignment/attempt, current claim/fence and active owner incarnation | A poll result, backend session, old lease or reused process name grants no mutation authority. Stale results may be reconciled only through separately authorized original-effect evidence handling. |
| Grant and allowance | Canonical grant identity/version and trusted grantor, scope, permitted operation/resource, expiry and revocation | Operational grants cannot silently widen accepted scope. All grants/limits needed by the bundle are read in the same canonical transaction; unsupported external-authority coherence blocks the affected operation. |
| Provider account/resource/payer | Qualified trusted connector/resource binding with stable charging identity, resource dimension/unit and version; secrets/handles are not budget identities | Aliases to one charged account cannot create fresh ceilings. Different unrelated accounts cannot be pooled without authority. Changing credential/session/model alias does not reset held or settled consumption. Missing or ambiguous payer mapping blocks dispatch. |
| External data and audience | Explicit typed mapping from `S` to conversation, artifact, memory, computer/session or delivery audience, under that owner's permission contract | Possession of a canonical reference grants no access to its target. Account-wide billing association does not expose another workspace's artifacts, decisions or task existence. |

A shared-account allowance is intentionally not scoped as a private child of one workspace. Its canonical identity represents the trusted shared charging/resource domain; each scoped reservation has an explicit authorized association to it. This allows several workspaces, and where explicitly qualified several actors, to contend for one ceiling without sharing parent visibility. Cross-scope association is allowed only through that typed trusted relationship. Ordinary child references must still retain their own parent and `S` components. There is no generic unscoped-ID join exception.

Existing UCI authentication, resource grants and credential owners are not replaced by self-issued ledger permissions. Authoritative AVEN grant/control facts required for the bundle reside in this database; their authorization basis and source bindings remain explicit. Before supporting a changing external grant/credential source, its synchronization, revocation/version ordering and fail-closed behavior must be qualified with the final send boundary. An old copied permission row or a pre-transaction network lookup cannot establish current external authority by itself. No network lookup is performed while holding a canonical database transaction.

### Relational and accounting constraints at commit

The following are obligations for the later physical schema and command implementation, not a selected layout. Constraints must be effective on every applicable connection. References that intentionally become optional during governed deletion remain explicitly optional; absence cannot mean successful evidence or authorization.

| ID | Required invariant | Enforcement / refusal obligation |
| --- | --- | --- |
| REL-01 scoped uniqueness | Identity components are non-null; private parent/child keys and references carry `S` and the relevant parent/version | A valid object ID from another scope or parent cannot satisfy a child reference. Qualified shared-allowance associations use the explicit exception above, never omitted scope checks. |
| REL-02 immutable history/current pointers | Accepted scope revisions, original command bindings, attempts and original action payload versions are not overwritten; current references point to existing compatible records | Record/scope/control/fence versions remain different quantities. Current-pointer change and required history share the transaction. No foreign-key disabling, unsafe cascade or history deletion to simplify an update. |
| REL-03 original command identity | `(S, command_id)` binds principal, operation, meaningful payload fingerprint/version and expected preconditions immutably | Same request recovers its original disposition; conflicting reuse refuses without modifying it. D01 also preserves owner/workspace/request admission identity across a fresh transport wrapper. |
| REL-04 exclusive current assignment claim | One current eligible claim for an assignment, with an attributable attempt/incarnation/fence | Concurrent claims cannot both succeed. Replacement appends an attempt and fences incompatible work without erasing old spend or effects. Old-fence writes cannot finalize current work. |
| REL-05 exact decision consumption | A consumed decision references one canonical authorization disposition and the complete matching action version/actor/preconditions | Duplicate consume, changed payload/target/audience or stale action cannot acquire fresh authority. Required consumption, intent, reservations and disposition commit together. Consumption is not proof of send or effect. |
| REL-06 reservation membership | Each reservation leg names the original scoped parent/action/attempt, the applicable trusted allowance, unit and binding/version basis | The complete applicable limit set is derived by trusted policy. A caller cannot omit its grant/account leg. Failure of any leg leaves no partially committed reservation. |
| REL-07 finite conservation | For each limit and unit, settled attributable consumption plus outstanding reserved exposure cannot exceed its finite ceiling at an admitted reservation | Validate exact unit/precision, nonnegative bounds, finite values and overflow/rounding behavior before mutation. Unknown exposure remains held. Retries, new parents, alias changes and expiry cannot replenish a shared ceiling. |
| REL-08 original settlement | A settlement/reconciliation identity is unique for its original reservation/action/attempt and evidence | Replaying evidence cannot settle/refund twice or transfer spend to a replacement. A lower observed cost releases only evidenced unused exposure under current policy; lease expiry or a missing receipt is insufficient. |
| REL-09 independent obligations | Projection, delivery, artifact-reference and memory-publication obligations retain stable subject/version/audience and original command correlation | Commit the canonical obligations with their bundle. External publication/repair occurs afterward through its owner; no conversation/blob/memory success is falsely included in the SQLite commit. |
| REL-10 governance and recovery | Required replay, unresolved-effect, approval-consumption and current-correction evidence cannot be removed through an implicit delete/expiry path | D12 policy must expose actual purpose, duration, access and exceptions. No indefinite retention default is invented; unsupported lifecycle/replay combinations block or require informed disposition. |

For REL-07, the finite recovery reserve is inside the parent total and applicable grant/account ceilings. Its reserved and consumed portions must be disjointly attributable so transfer into a recovery call does not charge or release the same capacity twice. Forward work cannot spend the protected recovery allocation; exhausting retained recovery authority/capacity stops automated maintenance, including receipt processing that would bypass it. Exact allocation policy, values and supported cost/pricing bounds remain validated inputs and later accounting detail, not an extra budget or invented production default.

If later trustworthy evidence establishes consumption above a previously qualified bound, record the actual overrun and its original attribution, close affected new spending and expose the failed bound/qualification. Do not clip usage, invent a refund or reject evidence to make counters appear within budget. The no-oversubscription guarantee applies to admitted reservations under valid supported bounds; it is not a claim that an arbitrary provider can never exceed its contract.

Constraint existence does not establish actor authorization, current external permission or substantive completion. The physical design must show where each invariant is enforced by effective keys/checks and where guarded command logic is needed. Composite relationships, current pointers and any deferred constraint must be valid at commit without disabling enforcement. Physical names, types, indexes, ordering and migration require the later schema design and qualification.

### One logical command owns one complete transaction

The owner applies a mutating command through the following mandatory sequence. This is a logical transaction discipline; it selects neither a threading library nor a connection pool or queue implementation.

1. Bound input size/work and authenticate caller/scope. Resolve only qualified trusted identity/resource mappings. A raw transport receipt or in-memory queue entry is not durable command acceptance or responsibility admission. Unauthorized requests do not create authority or require a canonical business row merely to record their rejection.
2. Give one logical command exclusive use of its transaction connection from transaction entry through proven commit/abort and cleanup. Another coroutine/thread/command cannot interleave work or commit it. A disconnect cannot return a connection to reuse while its original operation is still unresolved.
3. Establish the database's write-transaction serialization boundary before the canonical reads used to authorize a new mutation. A pre-read polling snapshot or cached budget is not sufficient. Re-resolve current canonical scope/versions, grants, controls, mappings and all affected limits within this boundary. The exact SQL entry mode remains unselected; the chosen implementation must demonstrate these semantics without external I/O in the transaction.
4. Check original command/admission identity. If a matching durable disposition exists, recover it under current inspection permission without reapplying the command. Its recorded expected versions need not equal today's versions merely to inspect historical success. A successor may inspect/reconcile with its own authorized identity; it cannot impersonate the immutable original requesting principal or turn the old result into a new grant. Changed original bindings are conflicts.
5. For an unapplied command, check the fixed expected versions and current operation authority. Refuse stale preconditions rather than silently update them and reinterpret the old owner decision. Apply all eleven-bundle requirements relevant to the command, including complete reservation legs, one-time decision consumption where needed, history and durable disposition. A canonical semantic refusal may itself have a durable disposition with no business mutation; database failure must not be mislabeled as a durably recorded refusal.
6. Commit all affected authoritative facts together, or leave the bundle aborted. End the database transaction and release its resources only after the driver outcome/cleanup is established. Error handling cannot commit the successful prefix of a bundle or retry only its tail.
7. Return the disposition/accepted-parent receipt only after the required durable commit. Publish/repair scoped views outside the transaction. Client disconnect, timeout or failed notification does not undo a commit. Durable accepted work remains discoverable through D07 even if its caller never receives the reply.
8. For effects, the committed preparation is only a prerequisite for the distinct D06 current-authority/handoff boundary. The transaction has ended before provider calls. Pause/revision/revocation/replacement/restore must still be safely ordered against actual send. The mechanism remains unresolved here; affected autonomous mutations stay unsupported until it is designed and qualified.

Each committed parent mutation advances its record version; control-sensitive changes also invalidate incompatible authority. Claim, grant, allowance and other non-parent changes retain their own relevant versions without pretending every poll changes the parent. The later D08 cursor/change protocol must represent those committed changes consistently; this section does not select an event log or public cursor format. Received/queued controls are distinguished from committed pause/cancel. A busy or failed database cannot truthfully acknowledge that a requested pause was committed when it was not.

### Bounded contention, readers and checkpoint pressure

One deployment-wide writer domain requires explicit operational bounds. The owner rejects unsupported or missing bounds rather than silently adopting existing conversation-store timeouts or reference-project defaults. Measurement determines supported values; these names describe inputs, not a chosen config schema.

| Work class | Required bounded behavior | Outcome when the bound cannot be met |
| --- | --- | --- |
| Command ingress/queue | Finite payload/operation size, total pending count/bytes, per-principal/account occupancy and qualified service resource caps. Deadline is capped by trusted policy and the parent/grant, not arbitrary client time. | Refuse or defer before canonical application with a scoped disposition; an ephemeral enqueue is never an accepted-parent receipt. Unauthenticated load cannot consume unbounded victim-account capacity. |
| Writer contention | Finite wait/retry/work budget. Each retry of a proven-aborted transaction retains original identity/preconditions and repeats current checks; never retry only the last statement. | Report not-applied only when abort/nonentry is known. A possible commit must first recover original disposition. No unbounded retry or authority renewal on backoff. |
| Transaction duration/complexity | Bound affected rows, query work and serialized command work; no provider, model, user, file-publication or other external wait inside the transaction. | An operation without a qualified bounded plan remains unsupported. Expiring a timer alone does not prove SQLite stopped or rolled back; cleanup/recovery still belongs to the original transaction owner. |
| Reads/polling/inspection | Bound result rows/bytes, query rate and snapshot/cursor lifetime. Close statements/snapshots on completion, disconnect or refusal before reuse. A slow subscriber cannot hold a database reader indefinitely. | Disclose unavailable/stale/incomplete observations; do not turn a failed read into an empty successful history. Pagination alone does not establish snapshot consistency; T8 must define its algorithm. |
| Control/recovery progress | Bound scheduling so permitted scoped control/inspection and retained recovery cannot be starved indefinitely by admitted bulk/polling work while the qualified host/storage is available. State explicit capacity and contention conditions. | Refuse/defer excess work honestly. No unconditional latency claim, emergency permission bypass or extra recovery allowance. If storage/current authority is unsafe, close fresh execution operationally without inventing a new parent state. |
| WAL/checkpoint/space pressure | Bound reader age, checkpoint work, WAL growth and free-space exposure, with qualified warning/stop thresholds and checkpoint ownership. Coordinate D14 capture through the owner. | Gate affected new work when safe bounds fail; retain original uncertainty. Do not weaken FULL, delete side files, create an empty replacement database or claim a checkpoint/database-file copy is an integrated backup. |

Required policy must cover payload/queue/read limits, write wait/retry/work bounds, control/recovery service capacity, checkpoint budget, WAL/free-space thresholds and supported clock/deadline interpretation. A deployment with absent/invalid values cannot activate the affected operation. These operational caps are separate from D10's attributed resource accounting; neither substitutes for the other. Host suspension and unqualified I/O faults cannot be converted into guaranteed wall-clock service by a timeout setting.

Denial and telemetry reveal the caller's own pending command/allowance reason and permitted shared-contention fact, not another account's IDs, task counts, artifacts, grants, balances or credentials. Full deployment diagnostics require their separately authorized operator scope.

### Interrupted-command and recovery dispositions

These labels describe command observations, not new parent states, wire enums or proof of remote effect. Recover by original scoped identity under current inspection authority.

| Observed cut | Canonical meaning / allowed recovery | Prohibited inference |
| --- | --- | --- |
| Refused before transaction admission | No applied mutation from that nonentered command; a transport-level rejection may have no canonical disposition | Do not issue accepted-parent receipts, claims or reservations from an enqueue/ACK. |
| Proven transaction abort, no original committed disposition | No bundle mutation from that aborted transaction. Retry only the complete command with unchanged identity/preconditions, fresh checks and remaining bounds where policy permits. | Do not repair a partial successful prefix or silently widen/revise the old command. |
| Commit confirmed, reply lost | Inspect and return the existing original disposition and canonical identities; repair projections separately | No second parent, reservation or consumed decision because the client is uncertain. |
| Commit result uncertain / driver operation unfinished | Keep original identity and resolve transaction state/disposition through qualified cleanup/recovery. Keep its connection unavailable for other commands until safe. | Timeout, cancellation, busy result, rollback request or closed client is not proof of no commit. |
| Original disposition absent after ordinary intact-ledger recovery | Only after exclusive ownership, transaction resolution and continuity/integrity/schema checks may absence establish that no matching canonical commit exists; new application still requires the original preconditions and current authority | A missing query result before old-owner/transaction resolution is not a safe retry decision, and absence alone is no universal provider no-effect proof. |
| Restore or missing post-backup facts | Absence/stale grant/control/approval rows remain a recovery gap; keep affected operations closed until current authority and original uncertainty are established | Never reuse restored consumed approval, refund unknown spend or assume a missing original action never happened. |
| Late original receipt after control/replacement/terminal closure | An authorized reconciler uses original action/attempt/reservation and trusted evidence identity; settle once and append permitted evidence within retained grants/expiry/reserve/aggregate limits | Reject stale worker mutation of current work; do not discard legitimate old-effect evidence, reopen/change terminal classification or attribute its cost/result to the replacement. |
| I/O/disk-full/corruption/incompatible schema | Gate unsafe work and retain inspectable qualified observations; require explicit integrity/recovery/migration disposition | Do not silently reset storage, disable constraints or durability, claim fresh progress, or open raw storage from a worker. |

A refusal is durable only if its disposition was actually committed. A read-only status response can be bounded and truthful without pretending such a commit exists. Correcting or deleting the underlying records later follows D12/D14 and cannot turn an old command identifier into a fresh permission. Unsupported evidence-retention/replay horizons require an explicit safe disposition; this section grants no hidden indefinite retention right.

Recovery must account for the selected deployment-wide boundary. A request to restore one account cannot overwrite shared payer/grant counters, other accounts' current controls, consumed approvals or newer mappings. No independently safe per-account canonical restore is implied by logical scoping. If the canonical file is unavailable or corrupt, fresh canonical mutation for every affected account is unavailable; only separately safe and currently authorized inspection may remain. D14 must establish the complete canonical capture and linked participant/reconciliation protocol before any supported restore is activated.

### Qualification criteria and requirement traceability

The following are future tests against the later selected physical implementation and environment, not tests run by this drafting turn. Each result must name SQLite/driver/Python build, effective settings, OS/filesystem/storage, host/supervisor boundary, clock/limits, workload, failure cut and unsupported faults. Inspect both persisted facts and external call counts where relevant; fake-provider results qualify only their exercised orchestration.

| ID | Objective assertion | Existing obligations |
| --- | --- | --- |
| DOM-Q01 | Two ordinary users/workspaces cannot substitute parent/child/action/command IDs or infer unrelated objects via reads, conflict errors or shared-budget diagnostics; trusted shared payer membership does not grant visibility | F, CAP-01/08, SEC-01, D03/D10 |
| DOM-Q02 | Concurrent duplicate admission, including a new session/transport wrapper, yields one original parent/disposition; changed principal/payload/preconditions conflict; authorized historical replay does not reapply against today's versions | D01, D08, LOCAL-W01/02, G |
| DOM-Q03 | Missing/null/cross-parent/version references and invalid current pointers fail without partial commits; effective constraints are verified rather than assumed from DDL or default PRAGMAs | T1/T2, GF-07, PERSIST-01 |
| DOM-Q04 | Competing claims establish one current attempt/fence; stale checkpoint/result mutation is rejected; permitted late evidence remains original and cannot complete the parent | D05/D07, B-LR02/03, LOCAL-W04-12 |
| DOM-Q05 | Competing cross-workspace and cross-parent reservations conserve every applicable parent/per-use/grant/shared-resource ceiling; failure of any leg commits none; payer aliases cannot mint another ceiling | D10, GF-06, LOCAL-W12 |
| DOM-Q06 | Duplicate/late settlement applies once to original identities; unknown consumption stays held; credential/mapping change, lease expiry, replacement and scope revision do not refund it | D10, B, GF-04/06 |
| DOM-Q07 | Exact approval cannot be consumed twice or for changed action/actor/audience; lost reply returns its original disposition; preparation alone never sends a provider request | D06/D13, D/F, B-LR02 |
| DOM-Q08 | Revision/pause/resume/cancel races reject stale expected versions; paused revision preserves pause and cancelled work needs explicit reopening; no old history/spend is erased | B-LR01, D01/D03, GF-12 |
| DOM-Q09 | Inject failures before/around/after every bundle commit and reply. Outcomes are complete commit or proven abort/explicit uncertainty; unfinished driver work cannot be reused by another command | D03, B, PERSIST-01 |
| DOM-Q10 | Hold reader/writer work and flood scoped polling/ingress under configured limits: queues, snapshots and retry work remain bounded; authorized control/recovery receives its declared service or a truthful refusal without bypass | D07/D10, OPS-01/02, CFG-01 |
| DOM-Q11 | Checkpoint/WAL/space/I/O/corruption/settings/schema faults close affected work without weakened durability, empty-ledger fallback, leaked data or fabricated receipts | PERSIST-01/02, D03/D14 |
| DOM-Q12 | Restart with intact state versus stale restore preserves original dispositions and uncertainty; missing newer controls/consumption/deletions block affected work; a one-account recovery cannot roll back shared counters or other accounts; old-owner/worker fresh writes/sends are refused | D02/D03/D14, SEC-02, GF-09 |
| DOM-Q13 | Protected recovery capacity is within all applicable ceilings; exhaustion/revocation stops further automated maintenance, including receipt processing that would bypass limits, while terminal classification remains unchanged | D10, B-LR04, GF-06/12 |
| DOM-Q14 | Conversation/projection outage cannot revoke admission; publication/memory/delivery failures retain separate repair/unknown dispositions without asserting cross-store commit or repeating completed work | D01/D11/D12/D14, A/E/G, LOCAL-W13-20 |

The preserved [81-row assessment](persistent-personal-agent/drafting/implementation_readiness_2026-11-07.md) and [source-based readiness delta](persistent-personal-agent/research/2026-11-07/reconciliation.md#readiness-delta-against-the-existing-81-rows) retain their historical snapshots. The domain-choice portion of D03/D10 is now closed. This candidate advances T1/T2/T6/T9 identity/transaction/contention contracts; physical enforcement, configuration and runtime proof remain open. All CAP-01-10, LOCAL-W01-20, A-G including actual isolated-computer C, B-LR01-04 and GF-01-12 retain their definitions and actual evidence status. No GF or runtime acceptance result is closed here.

SQLite [transactions](https://www.sqlite.org/lang_transaction.html), [foreign keys](https://www.sqlite.org/foreignkeys.html), [PRAGMAs](https://www.sqlite.org/pragma.html) and [WAL](https://www.sqlite.org/wal.html) were freshly consulted for this derivation. They support writer/snapshot, effective-enforcement and storage/checkpoint constraints; they do not qualify an AVEN binary or implementation. [The pinned source research](persistent-personal-agent/research/2026-11-07/provenance.md) supplies narrower implementation examples and their limits, not a dependency choice.

### Exact review boundary and following work

This continuation proposes the derived mappings, relational obligations, transaction discipline, bounded policy, recovery dispositions and qualification criteria above. The selected domain remains governing even if revisions to this candidate are requested. Earlier approved bytes/receipts remain preserved; historical pending/domain-open labels are interpreted through the new owner receipt, not silently edited.

Final actual-send ordering and revocation coherence remain the next dependency-sensitive engineering work after this section gate. Physical schema, driver/executor/build support, authenticated internal/public protocols, concrete supervisor/confinement and cross-store memory/artifact/D14 mechanisms still require their appropriate design/owner gates. No such mechanism is supplied by a shared database or a process-local lock. Step 5 remains unstarted. Approval of this bounded candidate permits continuing to the next applicable gate, not complete-specification approval, runtime qualification, database creation/configuration, implementation, activation, staging, commits or deployment.


## Technical Plan continuation: deployment-wide control and effect handoff

Section version: 2026-11-07, candidate 1. **Section review pending.** This bounded Step 3 continuation derives the [owner-selected deployment-wide arbitration scope](persistent-personal-agent/drafting/decisions/d06_deployment_wide_arbitration.md). The entire previously approved 143,819-byte draft is preserved before this append. The scope decision does not approve this candidate or qualify an issuing adapter.

### Governing boundary and explicit limits

One qualified UCI process mediates the dedicated deployment-wide SQLite ledger and contains the logically separate trusted dispatcher. Separately operated workers cannot open canonical storage or hold an alternate capability that bypasses required mutation checks. One deployment-wide **non-database arbitration boundary**, called `G` below, orders every admitted final effect handoff against all canonical changes that can invalidate it. `G` is a logical protocol role, not a selected Python lock, actor library, service, database table or wire token.

The protocol below specifies ordering, unique live ownership of an issue attempt, required durable facts, refusal/uncertainty and route obligations. Exact driver/executor and SQL entry statements, issuing transport/SDK hook, clock implementation, external-authority bridge, supervisor/containment and internal/public wire protocols remain concrete binding work. No physical schema, application code, database or infrastructure is created. No route is declared currently qualified for autonomous mutation by this section.

The principal cost is that slow transaction cleanup or local handoff can delay unrelated accounts' controls/sends. Bound that exposure and report actual contention/unavailability. Do not turn a duration limit into permission to release an unfinished operation, promise instant remote stop, or add independent per-account arbitration as a hidden fallback.

### Which operations must enter the same boundary

The safe default is that a canonical mutating command enters `G`. Only an operation established not to change any send prerequisite may use a separately bounded non-arbitrated owner path; unknown classification requires arbitration or refusal. Read-only snapshots do not grant issue authority and still obey their connection/scope/resource bounds. A purported observation that also settles/releases a reservation, changes a claim, consumes a decision or affects a current prerequisite must enter `G` for that mutation.

| Operation family | Required participation and authority |
| --- | --- |
| Parent/scope/action controls | Admission/revision, pause/resume/cancel/reopening, terminal classification and action/target/payload/precondition changes use the guarded canonical command path. Preserve immutable history and expected record/scope/control/action versions. Receipt of a control request is not its committed result. |
| Decision/grant/resource changes | Approval grant/decline/handled/revoke/consume, standing grants, grant expiry/revocation, allowance-ceiling or payer-binding changes and reservation release/settlement cannot bypass `G` when they change a send prerequisite. They cannot erase consumed approval or unknown spend. |
| Actor/account/workspace/link changes | Qualify the trusted source and order effective access/binding changes with issue. A request/model identifier, process-local cache or stale linked account cannot establish current authority. External changes require the coherence conditions below. |
| Worker and process authority | Claim, replacement, fencing/incarnation changes and transition into closed recovery/restore use the same ordering domain. Polling, a worker heartbeat or lease renewal alone never grants an effect. Time expiry still needs checking at actual issue. |
| Final issue or another issuing attempt | Every admitted issuing route enters the qualified hook under `G`. A queue, SDK retry/reconnect/redirect, subprocess or downstream computer cannot retain a permit and issue later without the same effective current-authority guarantee. |
| Result/receipt/reconciliation | Authenticate original action/attempt and evidence. Canonical receipt/accounting/control changes enter `G`; permitted late evidence is not an old worker's right to mutate current work or complete the parent. Bounded terminal maintenance remains separately authorized. |
| Maintenance/admin/bulk helpers | Cleanup, import, migration, restore, settings reload and private repository calls do not get a privileged bypass. If they alter prerequisites, order them here; if they cannot safely participate, close affected execution before the operation. |

The qualified owner is the only raw ledger accessor; an internal SQL helper cannot independently commit a control. A process boundary or guard label does not enforce this by itself. Later implementation must enumerate call sites and prevent direct tool/credential/egress and database bypass. The operation registry and its versions are part of qualification, not a promise that existing UCI routes already comply.

### Ownership, lock order and bounded scheduling

The mandatory acquisition order is **`G`, then the command's exclusive database transaction connection**. End/release the transaction before transport issue. Never enter `G` while already holding a transaction/connection that could block the current holder. A bounded read outside `G` closes its statement/snapshot before requesting an authority-changing operation. Cross-role callbacks must respect the same order.

One logical operation owns its `G` tenure and any transaction/issue attempt through completion or safe cleanup. Internal repository steps may run under that same trusted operation context; a new public command or recursively invoked tool cannot claim that context, re-enter a half-finished command or create a nested issue. The eventual primitive must handle cancellation, recursion and callback scheduling without deadlock or bypass. A process-local ownership assertion is not an authorization token and is never accepted from or serialized to a worker.

Use finite input/queue/transaction/cleanup/handoff budgets and declared control/recovery service capacity under the approved contention contract. Select no numeric production defaults here. Refuse/defer excess load with scoped reasons, including when one account's qualified work causes shared contention. Do not reveal another account's records or balances. A queued command has no canonical acceptance merely because it has an arbitration ticket.

If a driver/issuer times out but may still commit or submit, retain ownership until the operation's safe disposition is established. Do not force-unlock, recycle its connection, mint a second issue attempt or let a conflicting control report success over unfinished work. If bounded in-process cleanup cannot establish safety, gate fresh execution and use the separately qualified stop-confirmed owner recovery path; elapsed time is not stop evidence. Reachable authorized views may show last-known state/unknown availability, not fabricated progress or a committed pause that could not be recorded.

### One integrated control and handoff protocol

The labels H0-H7 describe logical phases of an effect attempt, not new parent states, schema enums or public messages. Identifiers are semantic correlations; their concrete encoding is unselected.

| Phase | Required behavior / ownership | Durable and external meaning |
| --- | --- | --- |
| H0 proposal/preparation | Resolve trusted scope, immutable action version, target/account/audience, meaningful payload and required grants/limits. Obtain the exact-action decision where policy requires it. Ordinary artifact/model/tool output is untrusted input. | A proposal, prepared payload or transport ACK gives no issue authority. |
| H1 bounded setup | Perform only separately authorized, costed and qualified preparation, such as connection establishment or staging within an allowed environment, before the final critical handoff. Re-check after any wait as required. | Setup effects have their own identities/authority/uncertainty where applicable. Calling something setup does not exempt credentials, egress or budget. |
| H2 enter/revalidate | Enter `G` as one current qualified owner operation. Open the bounded canonical transaction; validate actor/account/workspace, parent/scope/control/action, owner incarnation, assignment/attempt/claim fence, current grants/bindings, reservation coverage, exact approval/preconditions and supported route. Inspect the original command/action disposition before any fresh application. | A historical disposition can be inspected under current permission but cannot create another issue. A stale or unsupported prerequisite refuses new dispatch. |
| H3 durable authorization disposition | In one qualified transaction, persist the required original action/attempt and issue-attempt identity, complete applicable reservations, matching one-time approval consumption or its exact already-bound authorization, required history and durable disposition. If facts were prepared earlier, verify their original binding without consuming or allocating twice. | Commit establishes that this exact issuing attempt may have reached handoff; it does not prove that it did. Commit uncertainty suppresses issue from that unresolved path; recover original disposition rather than mint a replacement. |
| H4 finish DB / final hook | Establish successful commit and transaction/connection cleanup while continuously retaining `G`. The same live operation alone may enter the qualified actual issuing hook once. Enforce current time/deadline and the supported external-authority prerequisite at that hook; bind the exact immutable action/account/payload/preconditions. | All database transactions have ended before provider network submission. A final canonical snapshot is valid only because no prerequisite-changing canonical commit can intervene while `G` remains continuously held. It is not a cached permit usable after release/restart. |
| H5 refuse or irreversibly hand off | The qualified hook either proves refusal before any issue-capable submission, or crosses the actual non-bypassable irreversible transport boundary for the admitted attempt. A local unknown outcome is treated as possibly issued. Do not await arbitrary provider completion under `G`. | Synchronous construction of an async request, an enqueue or a task start is not this boundary. A downstream delayed issuing path needs equivalent actual-boundary enforcement or is unsupported. |
| H6 release and observe | After bounded proven refusal or legitimate/possibly issued handoff with no unfinished local issuing path that could later escape, release `G`. Await/collect bounded provider outcome outside database transactions and arbitration. A later control can now commit. | A legitimate earlier handoff may finish after pause/cancel/replacement. Releasing `G` does not settle outcome or refund reservations. |
| H7 reconcile/settle | A new authorized owner command re-enters `G` for canonical receipt/accounting changes. Correlate original action/attempt/issue attempt, trusted receipt identity and certainty; settle once within retained grants/expiry/recovery and aggregate limits. | No duplicate parent, new attempt attribution, silent approval reuse, blind resend, terminal reopening or fabricated success. Publication/delivery and parent assurance keep their separate predicates. |

If H1 setup itself issues an effect or incurs reserved spend, it independently uses the same required arbitration/issuing/accounting contract before the outer action enters H2. Do not hold the outer action's `G` tenure while waiting for setup, and do not label a mutating staging write harmless preparation to escape mediation. This is a separately bounded operation under the same parent limits, not an extra account or unrestricted launch grant.

H4 uses the post-commit canonical versions and facts established by H3, including that command's own authorized mutations and its exact approval-consumption binding. Old expected preconditions are not blindly treated as today's versions, nor is the original command reapplied to obtain a fresh permit. If the binding cannot be established unambiguously after commit, suppress issue and recover its disposition.

```text
Bounded preparation/setup, without the outer action's G tenure
    -> enter G -> canonical checks + authorization COMMIT -> end DB transaction
    -> still holding G: qualified actual hook -> refuse/issue -> safe release G
    -> observe provider outside G and database transactions
    -> re-enter G -> original receipt/settlement transaction -> release G
```

These are logical stages inside the selected owner/dispatcher boundary, not separate services. The hook must satisfy the conditions below before the issuing arrow is supported.

H3's durable issue-attempt identity belongs to the original action and attempt; it is not a worker-selected counter that can reset approval or accounting. Repeated submission/replay recovers that disposition. It cannot recreate a live H4/H5 capability after `G` tenure was lost, a client timed out or the owner restarted. The unique live ownership of the issuing invocation must be demonstrated by the eventual dispatcher primitive; database uniqueness and idempotency alone do not prove it.

At most one potentially issued invocation may arise from that durable issue-attempt identity. A second command cannot evade the rule by supplying a new issue-attempt ID for the same consumed authorization. It must either inspect/reconcile the original disposition or establish a separately permitted new action/attempt with the applicable fresh authority and bounds. No automatic successor receives the original live ownership.

A consumed decision prepared earlier is usable only as evidence of the same still-current, never-reissued authorization/attempt context. It is not a fresh grant for a replacement send. A new meaningful payload/action requires its own version and authority. Any qualified follow-up lookup or provider-idempotent reconciliation remains a separately authorized bounded operation under the original scope/key/retention rules; this section grants no generic resend right.

### Ordering claims and their proof obligations

The control's relevant event is its canonical committed change under `G`; the effect's relevant event is H5's qualified actual handoff, not H3's commit. All earlier checks must feed the same uninterrupted H2-H5 ownership. The following is a required argument for the concrete implementation, not a declaration that it already exists:

1. If an invalidating control commits before a new operation enters H2, canonical revalidation refuses the now-ineligible action. If it arrives while H2-H5 owns `G`, it cannot commit between that operation's canonical check and qualified issue. A request waiting in the queue must remain visibly pending rather than be reported as paused/cancelled already.
2. If H5 legitimately issues first, the control may commit after release and must stop later fresh issues. It cannot undo the previous remote action. Late outcome/cost stays with its original identities.
3. The argument fails if any invalidating mutation bypasses `G`, if the issuing hook actually schedules a later cached-permission send, or if an unfinished driver/callback is released into a new operation. Each is a qualification failure, not an acceptable weaker mode.
4. Time and outside-source revocation are not frozen by `G`. The actual issuing hook needs a qualified deadline/lease clock and current-source/revocation contract, including preemption/suspension. A prior success or periodically synchronized cache cannot establish either. If the concrete primitive cannot enforce the promised actual-boundary rule, that route remains unsupported for autonomous mutation.

No database/network atomic commit, universal exactly-once delivery, immediate remote cancellation or unconditional maximum stop latency follows. A local barrier alone does not fence another process; exclusive stop-confirmed owner replacement and confinement remain independent requirements.

### Final-hook and route qualification contract

Before admitting a route, retain its implementation/protocol/build pin, exact effect semantics, trusted account and credential mapping, immutable request binding, actual issuing function/hook, all asynchronous work before/after it, retry/redirect/reconnect/queue behavior, clock/deadline model, external permission/revocation source, cancellation meaning and correlated error/receipt/usage mapping. Identify every bypass surface and show how it is prevented. Unknown semantics or missing evidence block the affected route; a tool annotation or name does not make it read-only.

The hook must distinguish **proved not submitted** from **accepted or possibly submitted**. A proved pre-issue refusal requires a witness from the same qualified issuing boundary that no issue-capable queue, retry, thread, callback or child continues. An outer exception, timeout, abort request, absent response or failed audit write is not such a witness. Witness and original disposition are recorded through a qualified canonical command; if that record is lost, recovery may conservatively retain uncertainty.

An external provider's authentication at application time, its idempotency key or its best-effort cancellation does not automatically implement UCI's current control/fence/approval checks at actual send. Define a qualified authority bridge or provider/adapter operation contract where required. None is selected or presumed here. Credentials and account handles do not themselves grant action authority; denied/unknown policy lookup cannot fall back to a more privileged connection or backend.

| Route family | Mandatory adaptation / admission condition | Evidence and limits |
| --- | --- | --- |
| Model/API/connected-service/MCP calls | Bound current account/resource spend, exact requested operation and issuing path; preserve native domain/transport/effect/usage outcomes. Qualify or disable hidden retries, redirects, reconnects and downstream queues. | Existing per-turn allowlists/text MCP mapping are narrower; no current provider or MCP operation is qualified by its SDK label. |
| Browser/computer input | Bind user/workspace/computer/session generation, target/snapshot, capabilities, takeover state and exact input at the actual input-submission boundary. Human takeover/handback must invalidate stale automation and reconcile in-flight input. | Starting a session/job or a front-end request is not authority for all later remote inputs. Actual isolated-computer C, direct-port/credential/egress and revocation evidence remain required. |
| Terminal/CLI/file capability | Prevent arbitrary credential/egress/file routes bypassing the dispatcher. A launch grant cannot authorize unrestricted later effects. Only capabilities enforceable within their declared bounded environment and issuing contract may be admitted. | A working directory, subprocess flag, prompt prohibition, proxy environment or abort signal is insufficient. No current CLI or host shell is declared compliant. |
| Artifact publication / learned memory | Keep staged bytes, canonical reference/obligation and actual publication distinct. Qualify current authority at the actual file/publication or D11 owner's write boundary, with idempotent acceptance/publication/ACK recovery and D12 precedence. | A ledger publication intent does not govern an independent writer by itself. This protocol does not co-locate the memory owner, select a blob store or claim cross-store atomicity. |
| Proactive admission and monitoring | Canonical standing-grant matching/admission and related prerequisite mutations enter `G`; supported triggers keep stable occurrence identity and bounded acquisition/attention. Every subsequent effect crosses its qualified route separately. | Standing admission is not account access or exact-action approval; delivery failure cannot create another responsibility or regenerate work. |
| Notifications / result delivery | Bind exact original subject/version/payload, current audience/account and applicable action approval/limits; issue through a qualified route, retaining delivery uncertainty independently. | A delivered message is not parent completion unless agreed; retry must not regenerate artifacts or silently send to a changed audience. |
| Provisioning/cancellation/cleanup/recovery | Treat each effectful setup, containment, teardown or lookup under its explicit current or retained authority, original identity and finite allowance. Recovery does not create a privileged escape path. | Stop acknowledgement may be narrower than remote stop; exhausted/revoked maintenance authority stops automation. No provider/account/host is connected or provisioned here. |
| Incoming results and late receipts | Verify caller/evidence provenance and original action/attempt; use a narrow authorized reconciliation command for canonical updates. Reject stale-worker current-work mutation while retaining permitted original-effect evidence. | Passive receipt processing is still governed and bounded; it cannot bypass exhausted reserve or initiate an unapproved provider call. |

This matrix records mandatory binding/qualification work, not deferred removal of initial capabilities. The 81-row readiness baseline, U2 and A-G remain intact. It does not make a source reference's gateway, policy engine or native app AVEN's authority, or grant every specialist a powerful persistent computer.

### Crash, refusal and late-effect dispositions

These are effect/command observations, not new parent lifecycle states. Preserve all history and expose only currently authorized scoped information.

| Cut / observation | Required durable recovery and user-facing meaning |
| --- | --- |
| Before H3 durable authorization | No qualified issue of this effect is permitted from this path. An aborted transaction leaves no partial approval/reservation/intent bundle; any separately authorized setup effect retains its own disposition. |
| H3 commit unknown / driver unfinished | Suppress issue; retain original identity and ownership until safe transaction resolution/cleanup. A recovered committed disposition is not permission to mint a replacement live issuing invocation. |
| H3 committed, process dies before known H5 | Treat as possibly issued unless qualified original-boundary evidence proves non-submission. Even an action that in fact never sent may remain unknown. This conservative availability cost prevents blind replay. |
| Qualified H5 refusal before submission | Record the correlated no-submission witness. Release only evidenced unused exposure via original settlement; retain incurred setup/other costs. Consumed approval is not silently unconsumed or reusable. Any new forward action requires the applicable fresh authority. |
| H5 entered, local outcome unknown | Treat as possibly issued, even if the caller times out or the provider response looks like a tool/transport error. Do not release ownership while a local delayed issue can escape; after safe handoff of the outstanding operation, retain its original uncertainty. |
| H5 legitimate issue, control/replacement follows | Control fences later fresh work; original effect can finish. Reconcile its receipt/spend on the original action/attempt/reservation, not the replacement. Cancellation/partial/failed terminal classification does not silently change. |
| Provider responds, H7 receipt commit/reply fails | Recover original receipt/settlement identity and append evidence idempotently; no second effect or double settlement. A success string is not proof of substantive outcome or delivery. |
| Provider outcome or consumption still unknown | Perform only qualified lookup/idempotency within documented scope/retention and retained grants/expiry/recovery/aggregate limits; otherwise remain visibly unresolved for an informed owner decision. No refund from lease expiry or restored absence. |
| Restart or stale restore | Start closed, establish authoritative old-owner stop/fencing, fresh current incarnation and the approved storage/recovery checks. Never recreate old live arbitration contexts or issue handles from restored rows. Missing newer control/approval/consumption/deletion/effect facts block affected work. |

`G` is released only after a qualified outcome of the bounded local critical operation, or after the whole old owner is authoritatively stopped/fenced and recovery establishes replacement ownership. Releasing a semaphore or cancelling an await is not a substitute for that outcome. Supported cleanup must not wait for arbitrary remote completion under `G`; the distinction between a local issuing invocation that can still send and an already legitimate outstanding remote effect is explicit.

Retained maintenance after terminal partial/failure/cancellation remains limited to the approved original receipt/lookup/containment scope, with current identity/workspace, policy/grants, expiry/revocation and finite recovery/aggregate capacity. A late success can append evidence; it cannot reopen/reclassify the terminal parent, authorize replacement forward work or erase its uncertainty history. If trustworthy evidence exceeds a qualified spend bound, retain the actual original overrun and stop affected new spending rather than clip usage or invent a refund.

### Qualification criteria and linked requirements

HND-Q identifiers below refine existing obligations; they are future test cases, not new product requirements or executed results. Each result must name actual owner/driver/adapter/transport/OS/storage/clock/supervisor/configuration versions, finite limits, scoped fixtures and fault cuts. Instrument the real issue boundary and external call/effect counts; mocks establish only their exercised orchestration.

| ID | Objective future assertion | Existing obligations |
| --- | --- | --- |
| HND-Q01 | Enumerate all canonical invalidating commands and admitted issuing routes; unregistered/unknown/bypass paths cannot mutate or issue. Two ordinary users cannot forge actor/scope/guard context or inspect unrelated effects. | D06, SEC-01, F, DOM-Q01 |
| HND-Q02 | Race each parent/action/approval/reservation, grant/payer/identity, worker/fence and restore invalidation against the actual hook. A control committed first refuses the different stale-worker action before provider execution, separately from duplicate suppression. | B-LR02, D06/D10/D13, DOM-Q04/07/08 |
| HND-Q03 | A legitimate handoff before control may complete afterward; its original receipt/cost is retained without a fresh send, replacement attribution or terminal reopening. | B-LR03/04, B/D, DOM-Q06/12/13 |
| HND-Q04 | Repeated command, lost response, callback and owner restart cannot recreate a live H4/H5 invocation from the same durable authorization or reuse consumed approval. | D01/D03/D13, GF-04, DOM-Q02/07/09 |
| HND-Q05 | Inject crash/disconnect/timeout before/around/after H3/H5/H7. Preserve complete commit, proven abort or explicit original uncertainty; no issue on unresolved commit and no partial reservation bundle. | B, D03/D10, DOM-Q05/09 |
| HND-Q06 | A claimed pre-issue refusal is accepted only with qualified evidence that no queued retry/thread/callback/child can issue; a failed/absent witness remains unknown. | D06, GF-04/05, DOM-Q07/09 |
| HND-Q07 | Delay/preempt/suspend around the final clock check and transport hook; expire lease/action/grant/deadline at the boundary. Enforce the stated supported current-expiry rule or refuse qualification. | D06/D09, B-LR02, OPS-02 |
| HND-Q08 | Revoke/switch external account/link/credential while preparing and issuing; stale mirrors, lookup failure and unsupported coherence cannot authorize the operation or select a more privileged fallback. | D06/D13, SEC-01, D/F |
| HND-Q09 | Exercise recursive callbacks, public re-entry, driver cancellation and lock-order inversion. No unfinished connection/operation is reused; no hidden nested issue or force-release admits conflicting control. | D03/D06, DOM-Q09/10 |
| HND-Q10 | Under supported cross-account load/slow local operations, queue/transaction/cleanup/handoff and control/recovery service/refusal meet declared bounds without leakage or extra allowance; pending controls are not falsely acknowledged as committed. | OPS-01/02, CFG-01, D10, DOM-Q10 |
| HND-Q11 | Trace SDK retry/redirect/reconnect, delayed body submission, network setup and downstream computer/job queues. Each possible new issue is mediated at its real boundary under current authority; unsupported paths are denied. | D04/D06, GF-04/05, C/D/F |
| HND-Q12 | Double-start, unconfirmed old owner, stale worker and restored rows cannot establish replacement authority or a fresh send; current pause/cancel and newer shared accounting/approval facts survive or block return. | D02/D03/D14, SEC-02, DOM-Q12 |
| HND-Q13 | Artifact/D11 publication has its actual fenced boundary and original accepted/publication/ACK recovery; stale proposals/restore cannot undo correction/deletion or invent cross-store commit. | D11/D12/D14, DOM-Q14, GF-08/09 |
| HND-Q14 | Delivery failure/unknown response preserves original subject/version/audience; permitted retry does not regenerate work, change target or claim delivery/parent success without evidence. | E/G, D08/D13, LOCAL-W13-20 |
| HND-Q15 | Actual isolated-computer/terminal/file/service paths cannot bypass through direct ports, credentials, ambient filesystem/network access or unsafe takeover/handback. A host shell or mocked screenshot cannot pass. | CAP-05, actual C/F, GF-05/10 |
| HND-Q16 | Retained late receipt/lookup/cleanup stops on expiry/revocation/reserve exhaustion while preserving the unresolved obligation and terminal classification; observed overrun is recorded rather than hidden. | B-LR04, D10, DOM-Q06/13 |

The earlier [abstract arbitration study](persistent-personal-agent/drafting/d06_control_send_scope_gate_2026-11-07.md#bounded-abstract-stress-exercise-and-its-limits) demonstrates the logical need for shared ordering and a separate actual-time hook under explicit assumptions; it does not implement this protocol or qualify a route. [Pinned UCI/reference source evidence](persistent-personal-agent/research/2026-11-07/provenance.md) retains its bounded static scope. No new comparative platform winner, service cost or compatibility claim is made.

### Readiness and exact review boundary

This candidate advances the common D06/T3/T4 ordering, durable uncertainty, complete-mediation and route-qualification contracts within the selected global scope. The original 81-row assessment and later deltas remain historical evidence; this section does not mark T3/T4, SEC-01/02 or any runtime criterion complete. All five pillars, CAP-01-10, U2/LOCAL-W01-20, A-G, B-LR01-04 and GF-01-12 retain their requirements and actual status.

Approval concerns this exact logical protocol and its conditions, not a working send primitive. Concrete issuing/clock/external-authority/credential and confinement bindings remain qualification/design blockers; an affected route stays unsupported until they are met. A materially new dependency, trust boundary or product/support promise requires its owner gate. Schema/driver/executor, internal/public transport, cross-store publication, D14 participant capture, configuration, operations and the file-complete Step 5 plan retain their appropriate later work.

The next immediate gate is review of this new continuation. The earlier arbitration-scope choice remains recorded even if revisions are requested. Step 5, complete-specification approval, independent Goldfish closure, implementation, database operations, provider connection, policy activation, staging, commits and deployment are not authorized by approving this bounded section.


## Detailed Implementation Plan: Slice 1 responsibility lifecycle

Section version: 2026-11-07, candidate 1. **Scoped plan review pending.** The owner explicitly changes delivery to reviewed slice-by-slice work in [the new direction receipt](persistent-personal-agent/drafting/slice_by_slice_owner_direction_2026-11-07.md). This authorizes preparation of this first-slice Step 5 candidate before completion of the whole-platform specification; it does not authorize coding or waive the remaining AVEN requirements.

The **single implementation list** is [Slice 1 Responsibility Lifecycle Implementation Plan](persistent-personal-agent/implementation/slice_01_lifecycle_plan.md), incorporated by exact identity below, with its [machine-readable file inventory](persistent-personal-agent/implementation/slice_01_file_inventory.json). The rendered inventory and ordered T1-T8 tasks are one maintained plan, not a second divergent implementation list. Read both the plan and the governing approved design when implementing after authorization.

| Review artifact | Bytes | SHA256 |
| --- | --- | --- |
| `slice_01_lifecycle_plan.md` | 81733 | `65139ee2119a6955f9379e548dd54d8b79b756ddccb71648fea263dd4841bf8d` |
| `slice_01_file_inventory.json` | 23064 | `2d23bcd66474ed8dea569582647dbca761ffc463ef845cd49c6e7edf8f870337` |
| `slice_01_locale_contract.json` | 11129 | `ca0a7e635a1fce107ab0054040e012d1e1774f889b0803b73b45f255b08f59ca` |
| `slice_01_source_evidence.json` | 32316 | `b894f565179f5d5fd6d7f2b1fadc44fd56c40af9490e2bb0d4ca81ae9a610ae0` |

The inventory enumerates **95 implementation files: 44 creates, 51 modifications, zero deletions**, with exact paths, rationale and task/verification ownership. No source, schema, test or generated API file has been created/modified during this planning turn. Those are proposed future changes. [Plan verification](persistent-personal-agent/implementation/slice_01_plan_validation_2026-11-07.json) records source/path coverage, the author self-review and preservation; documentation checks do not establish working software.

The slice delivers authenticated tracking admission/durable identity, immutable revision and guarded pause/resume/cancel/reopening, original command recovery, HTTP command/read plus SSE snapshot/feed continuity, visible desktop/mobile status/history and scoped interruption/compatibility tests. It records a blocked planning intent and honestly reports waiting for execution support. It cannot run a specialist/provider/computer or certify the broader outcome as complete.

Review-significant new bindings are explicit in the plan: isolated evaluation-only activation, native authenticated synthetic users and preserved learner denial, one FastAPI/container-owned lifecycle service, stdlib sqlite3 on a qualified fixed SQLite runtime, one owned database thread with lifetime native ownership and shared G/source ordering, exact v1 endpoints/schema/cursors, finite test-only profile limits, and route-owned UI/recovery. These proposals are reviewed as part of this plan; they are not silently treated as earlier approvals. No new runtime package is proposed.

Current metadata observation is Python 3.12.10 with SQLite 3.49.1, without a database connection. The plan requires linked SQLite 3.51.3 or newer and actual qualification before real storage acceptance. A supplied qualified interpreter is an explicit environment input; unsupported/skipped/mocked tests cannot be called slice acceptance. No interpreter or dependency was installed here.

The entire previous approved draft remains the exact first **175,817 bytes**, SHA256 `f08a0721ae8e7e3b1c223dc4a778dd7d169caa635f584df6707b964f6aae80d2`. Prior decisions/approvals/research/validations and the 81-row assessment remain unchanged. Full CAP-01-10, U2/LOCAL-W01-20, A-G including actual isolated-computer C, B-LR and GF-01-12 requirements remain retained for subsequent slices and qualification. There is no full-specification finalization, independent Goldfish closure, production activation or completed AVEN capability claim.

The immediate gate is **review of this exact scoped implementation plan and its incorporated artifacts**: approve it as the Slice 1 design baseline or request revisions. Coding remains subject to the owner's explicit go-ahead after review. This section does not trigger implementation agents, commits, database creation, environment installation, external provider/account operations, activation or deployment. No new source implementation begins merely because a plan file exists.
