# AVEN: one accountable personal agent inside UCI

* **Author:** Codex
* **Status:** Approved sections preserved; D01-B, D02-A, D03-B and D04 E-A native bounded execution direction approved; D05 worker placement owner decision pending
* **Date:** 2026-11-03
* **Workflow:** `egm-draft`, pre-Step-5 owner decision gates only. D01-B governs admission; D02-A initial availability; D03-B the ledger arrangement; D04 selects E-A as the initial execution design direction only. Concrete database engine/schema/storage layout, worker placement, transport, computer provider/external platform, deployment topology, infrastructure budget and D06 handoff protocol remain unselected. Detailed Implementation is unstarted and requires separate authorization.
* **Current approval/gate date:** 2026-11-04

All three approved section bodies are preserved unchanged, including Alternatives Considered and its historical option statuses. Earlier pending-review/selection statements inside them describe their checkpoints. [The section approval receipt](persistent-personal-agent/drafting/alternatives_owner_approval.md) and later decision receipts record the explicit owner decisions; [the live register](persistent-personal-agent/drafting/owner_decisions.md) records what remains unresolved. Section approval is distinct from later owner choices and from complete-design approval.

The authoritative conceptual baseline is [the approved concepts brief](persistent-personal-agent/concepts_brief.md) at commit `5f8616af0faa0cd411be270742f2790b50ab01e6`, SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`. [Final alignment](persistent-personal-agent/owner_alignment.md) and the owner's subsequent explicit selection of `egm-draft` authorize this drafting stage. The approved brief remains unchanged. Its earlier pending-alignment label is historical, not an unresolved approval.

The initial section follows the installed EGM design template and establishes purpose, required outcomes and boundaries without selecting an architecture or establishing implementation readiness. [Initial intake](persistent-personal-agent/drafting/intake.md) and [initial-section verification](persistent-personal-agent/drafting/overview_validation.json) describe the historical Overview checkpoint. [Technical evidence](persistent-personal-agent/drafting/technical_evidence.md) and [Technical Plan verification](persistent-personal-agent/drafting/technical_validation.json) retain that investigation; [Alternatives section verification](persistent-personal-agent/drafting/alternatives_validation.json) retains the approved Alternatives checkpoint and its preservation checks.

[Earlier approval and owner-gate verification](persistent-personal-agent/drafting/owner_gate_validation.json) records the preceding approval/decision-register checkpoint. Those evidence files remain unchanged and describe their recorded snapshots, not newly executed qualification.

[The D01 decision receipt](persistent-personal-agent/drafting/decisions/d01_independent_admission.md) records the governing admission policy and its limits; [D01 verification](persistent-personal-agent/drafting/d01_validation.json) preserves that checkpoint, at which D02 was pending. Those records and all approved section bodies remain unchanged; the later D02 receipt and live register carry the current availability decision and next gate.

[The D02 decision receipt](persistent-personal-agent/drafting/decisions/d02_host_dependent_recovery.md) records the initial availability promise; [D02 verification](persistent-personal-agent/drafting/d02_validation.json) retains the checkpoint at which D03 was pending. Those records remain unchanged; the later D03 receipt and live register carry the current arrangement decision and next gate. No approved section body is rewritten.

[The D03 decision receipt](persistent-personal-agent/drafting/decisions/d03_dedicated_embedded_ledger.md) records the repository-arrangement choice and its limits; [D03 verification](persistent-personal-agent/drafting/d03_validation.json) retains that checkpoint, at which D04 was pending. D03's engine/physical design and qualification remain open follow-ups; the execution direction comes from the later explicit D04 decision, not an inference from the ledger.

[The D04 decision receipt](persistent-personal-agent/drafting/decisions/d04_native_bounded_execution.md) records E-A's selected direction, mandatory real-computer qualification and retained E-B/E-C alternatives. [D04 verification](persistent-personal-agent/drafting/d04_validation.json) records this minimal metadata/decision update. The next primary register gate is D05; D03's engine and D06's handoff remain open, and no implementation-ready or runtime-qualified design is claimed.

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
