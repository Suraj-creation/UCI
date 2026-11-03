# Remaining owner decisions and next EGM gate

Date: 2026-11-04. Status: D01-B approved as the governing admission policy; D02 is the single active gate; other choices remain open. [Section approval](alternatives_owner_approval.md), [D01 decision](decisions/d01_independent_admission.md), [approved draft](../../design_draft.md), [current verification](d01_validation.json).

## Source of truth and decision procedure

The approved Q1-Q3 Technical Plan and Alternatives Considered at `bc852c5f3732ece97c522bac6397c145ccd9e561` remain unchanged. The later explicit D01 decision now governs admission/receipt semantics; it is an owner decision addendum, not a rewrite of those approved bodies or a selected physical implementation. The actual installed `egm-draft` rule 13 requires up to three unranked mechanisms with trade-offs/failure conditions and one owner choice at a time. Step 5's readiness condition leaves no impactful decisions to an implementer, but the owner has not authorized starting that section.

The next gate is **D02 only**, limited to the execution-availability promise. D01 is decided; D03-D14 remain a dependency register rather than simultaneous requests for answers. IDs/order are administrative, not rankings of architectures. Other U1 user/resource/host inputs remain open where not answered by D02. No silence, section approval or evidence collection counts as selection.

Every candidate retains UCI responsibility authority, the five pillars, all CAP obligations, U2/twenty LOCAL-W checks, A-G and the existing GF statuses. Qualified dispatch, scoped authority, bounded work, explicit uncertainty and meaningful assurance are constraints; no option may waive them.

## D01 — Decided: independent responsibility admission

**Question presented:** Must responsibility acceptance commit jointly with the conversation records required at admission, or may the canonical responsibility commit independently while conversation/task views are durably projected and repaired?

**Owner decision:** Option 2, D01-B, is approved as the governing cross-backend policy. [The decision receipt](decisions/d01_independent_admission.md) records the exact scope. Canonical admission atomically commits accepted responsibility/scope/initial revision, idempotency identity, initial lifecycle state, durable dispatch eligibility and durable projection intents before an accepted receipt. Projections may lag/fail and be repaired idempotently; they cannot lose, duplicate, revoke or independently complete accepted work, and cannot confer dispatch authority.

**Retained alternative:** D01-A joint admission is conditional for a future explicitly chosen and qualified backend combination. It is not the governing cross-backend policy and is not universally rejected. The comparison below retains its transaction/availability trade-offs. Neither this policy decision nor its wording selects S-A/S-B/S-C, a physical database, a service, a worker, an execution platform or a deployment.

This chooses acceptance/commit semantics, not a database brand, physical file/server, worker process, execution platform, provider or deployment. It applies across the three execution strategies. A shared database can still expose separate logical commits; an independent logical ledger need not be a separate service. Task Board remains a manual planning/projection surface in both options and is not implicitly included in a distributed transaction.

| Option | Mechanism | Implications and trade-offs |
| --- | --- | --- |
| D01-A: joint admission boundary | One qualified command transaction commits the responsibility, accepted scope/dispatch intent and the conversation records required for that admission before returning acceptance | Admission can give an immediately consistent required conversation link; couples support, migration and availability of those records. Parent responsibility still has its own lifecycle and may outlive a conversation |
| D01-B: independent responsibility admission | Commit canonical responsibility/scope/dispatch plus durable projection intents; return its receipt independently of conversation/card projection; repair those views idempotently | Separates accepted work from view/backend availability and lifetimes; requires visible projection lag, reliable repair, correlation and coordinated restore. Projection failure must not cause another parent |

**Failure conditions applying to the options above:** D01-A fails qualification if the selected repository cannot actually join the required records atomically, if admission becomes unsupported on promised backends without disclosure, or if conversation deletion implicitly erases accepted responsibility. D01-B fails if missing projections lose work, a card/conversation becomes authority, retry creates another parent, or separate commits are misleadingly described as atomic. Neither permits acceptance before canonical responsibility plus recoverable dispatch is durable.

**Available evidence:** Q1/E1 records SQLite transaction primitives and separate turn-admission operations; current PocketBase client reads/updates do not establish the required server-side joint transaction. Q1/S-B already records the independent-ledger/projection alternative. Existing Task Board identity is separate from workspace conversations. These are static findings, not tested complete implementations of either option.

**Dependencies and missing evidence:** D01-B settles the governing acceptance semantics, including an accepted receipt with explicit projection lag/unavailability. D02's availability/backend support expectations and D03's repository capabilities still require decisions before physical binding. The eventual candidate must qualify canonical atomicity, crash/duplicate/projection-repair/restore behavior; no such runtime qualification is performed here. A joint backend-specific variant needs a later explicit decision and qualification, not an automatic fallback.

**Why this gate was first:** It defines what the acceptance receipt means and what must share a commit, before physical store/platform/worker choices are mistaken for that contract. The workflow does not mandate this order, and it was not a preference for S-A or S-B. The recorded D01-B answer constrains compatible configurations; it does not by itself qualify or select S-A/S-B/S-C as a complete storage implementation. A future joint variant remains conditional, and S-C must qualify actual server commands for the chosen semantics.

**Current recorded choice:** D01-B, explicitly supplied by the owner. No downstream store/execution/placement selection is inferred. The three receipt/projection classifications and lost-response handling are normative in the decision receipt; they are not new parent lifecycle states.

## Remaining consequential owner decisions

The mechanisms below are open candidates or bounded policy patterns derived from Q1-Q3, not recommendations. Their evidence references point to [the existing technical ledger](technical_evidence.md); no investigation or experiment is rerun. Future qualification/targeted research listed here requires appropriate separate authorization.

### D02 — Active gate: execution-availability promise

**Precise owner question:** Which execution-availability promise should the initial supported design target: host-dependent persistent/recoverable work, or provisioned browser/device-independent continuous execution within a qualified operating boundary?

| Option | Product promise and consequences | Failure/qualification boundary |
| --- | --- | --- |
| D02-A: host-dependent persistence and recovery | Promise persistent records and eligible recovery/progress when the configured execution host/dependencies are available; disclose that host sleep/outage prevents progress | Fails the promise if accepted work is lost inside its qualified persistence boundary, stop states are cleared on return, or stale/unreachable observations look like confirmed progress. It does not promise continuous execution |
| D02-B: provisioned continuous execution | Design additionally targets progress without the user's browser/device remaining open, using explicitly provisioned and operated infrastructure within a stated qualified boundary | Adds availability, dependency, operations, cost and privacy requirements. The host/store/worker arrangement must demonstrate the stated operating promise; this is not unconditional uptime or permission to provision anything now |

Availability levels A (persistent history), B (recoverable execution) and C (provisioned continuous availability) are distinct from acceptance scenarios A-G. Scenario C's actual isolated computer test remains required under either option, as do all other retained obligations. No option is ranked or selected.

**Scope of this gate:** Choose the product/operating promise only. Neither answer selects a physical database, separate service, worker placement/process, execution platform, hosting provider, transport or topology. A separately operated availability promise need not mean a separately deployed worker service; that remains D05. First users, private-resource permissions, exact operating targets and data/host placement remain open owner inputs rather than assumptions.

**Evidence/dependencies:** Existing scope/coordination mechanisms and Q3's A/B/C distinction support the questions, not an SLA. Owner inputs still needed: first users, private-resource access, availability objectives, acceptable host/data placement and operating limits. Actual storage/host failure and restore evidence is missing. This constrains D03-D06 and D14.

**Current recorded choice:** None. No default. D02 follows the existing dependency register, not a plugin-prescribed topology choice. D01's canonical-only dispatch rule applies under either availability promise.

### D03 — Qualified canonical repository and conversation-backend support

**Question:** Which repository configuration will implement the chosen commit semantics for the promised host/backend combinations?

**Alternatives:** S-A extends qualified scoped SQLite; S-B keeps UCI's ledger independent of conversation backend; S-C uses qualified server-side transactional commands. All remain unselected/not rejected. S-B is an ownership/placement property and can overlap a server-backed implementation; the final decision must specify a coherent configuration, not force these labels into unrelated database brands.

**Consequences/failure:** Shared transactions couple lifecycle/support; independent projections add repair/restore work; a server adds schema/authentication/operations dependencies. Any configuration fails if it lacks actual atomic/versioned authority operations or silently claims unsupported backend parity.

**Evidence/dependencies:** Q1/E1 supports primitive reuse and identifies client-side limits. Deployed server hooks, storage durability/concurrency, combined operations and migration/restore are unqualified. Needs D01/D02 and U4 support requirements; physical engine/provider remains open until explicitly chosen and qualified.

### D04 — Execution integration strategy and qualified capability scope

**Question:** Which execution binding, for which supported capability/version boundary, should carry the accepted work?

**Alternatives:** E-A native bounded execution; E-B narrow computer adapter with UCI authority; E-C bounded external platform with UCI authority. No ranking/default is assigned.

**Consequences/failure:** E-A adds responsibility/enforcement work around existing seams; E-B adds computer/session/isolation/cleanup and split-failure work; E-C adds remote identity/authority/protocol/data/service mappings. Any fails for unmediated required effects, competing parent authority, missing retained evidence/limits or unsupported agreed capabilities. A concrete effect class may stay blocked without rejecting the whole strategy.

**Evidence/dependencies:** Existing tools, allowlists, immutable artifacts and pinned upstream patterns support comparison only. Common U2/A-G results, real computer isolation, full integration/operating costs and service/account/data terms remain missing. Depends on D01-D03, D06 and the actual computer/resource need; no provider/platform is chosen by section approval.

### D05 — Worker placement and operational lifetime

**Question:** Should qualified background workers share the application host/process lifetime or run as separately provisioned workers?

**Alternatives:** Application-host workers with the qualified canonical dispatch/recovery boundary; or separately provisioned workers sharing that authority through explicit authenticated protocols. Neither necessarily requires a new product service.

**Consequences/failure:** Shared placement has fewer deployment boundaries but loses progress with that host/lifetime; separation adds deployment, scheduling, identity and coordinated-failure obligations. Both fail if ephemeral task creation is treated as durable dispatch or no running infrastructure exists for the advertised promise.

**Evidence/dependencies:** Current request preparation creates asynchronous tasks after separate admission operations; coordination is reusable but not a whole dispatch contract. Needs D02-D04 and measured capacity/failure requirements. No evidence currently selects placement, scale or topology.

### D06 — Enforcing handoff and credential boundary

**Question:** Which trusted sender arrangement will prevent every admitted mutating capability from bypassing current UCI authority?

**Alternatives:** A non-bypassable in-process trusted dispatcher with confined workers and mediated account access; or a separately isolated trusted execution gateway/broker with scoped authenticated requests and current-authority checks. Either needs a concrete serialized handoff protocol; a cached permit or gateway name alone is insufficient.

**Consequences/failure:** The first must prove containment of all local/CLI/network paths; the second adds a security/availability boundary and operational protocol. Both fail if a worker can use reusable credentials or an unguarded port to send a fresh effect after losing authority. Legitimately handed-off remote work may still finish late.

**Evidence/dependencies:** Captured provider allowlists are real narrower enforcement; current CLI/sandbox/MCP gaps and the four abstract traces explain the stronger requirement. No end-to-end sender/session deployment is qualified. Depends on D03-D05 and U3/U6 credential/data policy. Exact algorithms/packet fields can be engineered only within the owner-approved enforcing contract.

### D07 — Durable dispatch wakeup mechanism

**Question:** How should workers discover committed eligible work without making the wakeup mechanism authoritative?

**Alternatives:** Poll the qualified canonical outbox; or use a broker/stream as a wakeup accelerator while retaining canonical durable intent/discovery.

**Consequences/failure:** Polling trades load/latency for fewer components; acceleration adds delivery, identity and operations dependencies. Either fails if a lost wakeup loses accepted work or duplicate wakeups create duplicate authority/effects. Neither permits broker state to replace UCI's ledger.

**Evidence/dependencies:** Current coordinator-expired-ID discovery can lose ephemeral indexes, and leased SQL work in an upstream is a reference rather than a UCI choice. Depends on D02/D03/D05; actual volume, latency, failure/replay and broker durability/support evidence are missing. No broker or polling interval is selected.

### D08 — Responsibility command/event transport

**Question:** Should responsibility operations extend a versioned existing surface or use a separate linked API/change stream?

**Alternatives:** Qualified additive/versioned command/event mappings alongside current turn transport; or a separate responsibility API/change stream with explicit conversation links and one canonical identity.

**Consequences/failure:** Extension must preserve old parsers, enums and clients; separation must avoid conflicting identities, stale projections or permission rules. Both require durable dispositions, snapshots/cursors and rejection of stale scope/action commands.

**Evidence/dependencies:** Existing versioned turn commands, ACKs and replay are reusable; their read shapes lack the complete parent/action contract. Needs D01/D03 and D13's supported interface policy, plus compatibility/reconnect/adversarial evidence. Exact endpoints/type names are later planning details only after the external contract is approved.

### D09 — Proactive admission and attention policy

**Question:** What reusable standing authority may scheduled/event/contextual work use, and when may it demand attention?

**Alternatives:** Narrow grants attached to a specific responsibility/routine; or explicitly granted standing admission for allowlisted purposes/sources with finite per-use/aggregate limits. Both keep out-of-scope contextual opportunities as proposals unless a separately matching standing admission grant exists. This concerns authority scope, not a choice to build a new policy-template service.

**Consequences/failure:** Narrow policies increase repeated configuration; reuse needs stronger purpose/equivalence/expiry/feedback controls. Neither allows monitoring all data, unbounded new goals, silent urgent exceptions or regeneration of completed work after notification failure.

**Evidence/dependencies:** Cron has owner/schedule/recursion guards but not the complete occurrence/attempt/delivery contract. Needs D02/D04/D06-D08, permitted event sources and owner quiet/urgent/notification preferences. Source-specific semantic keys, overlap/cooldown, missed-run and attention behavior still need defined evidence; current fixture examples are not policy approval.

### D10 — Finite allowance scope and unknown-cost policy

**Question:** What scope of finite allowance enforcement and unknown-cost/recovery policy should the design support?

**Alternatives:** Required hard limits per responsibility under existing account/resource policy; or those same parent limits plus an explicit shared-account aggregate ceiling across concurrent responsibilities. Both retain whole-parent accounting across children, retries, monitoring, sessions, artifacts and delivery. This does not require introducing named policy-profile abstractions.

**Consequences/failure:** Parent-only accounting does not itself bound the sum of concurrent responsibilities; an additional account ceiling adds shared reservations/concurrency and oversight. Neither may silently use illustrative fixture numbers, refund uncertain spend on lease expiry, or claim a hard money cap without a qualifying upper bound. When authority/reserve is exhausted, uncertainty stays visible and new calls stop.

**Evidence/dependencies:** Existing turn-local consult and process-local sandbox limits are narrower. Owner values for money/tokens/time/retries/concurrency/bytes/notifications and unknown-effect escalation are missing, as are account-specific prices/usage bounds and settlement evidence. Depends on D02-D06/D09; choosing a numeric ceiling is owner policy, not an implementer's guess.

### D11 — Learned-memory write/conflict discipline

**Question:** How should background learned-memory writers prevent cross-process lost updates while preserving scoped correction/deletion?

**Alternatives:** One durable scoped logical write owner; or qualified versioned cross-process compare/update with explicit conflict resolution.

**Consequences/failure:** Single ownership adds availability/recovery obligations; concurrent versioning adds conflict/retry and correction semantics. An in-process lock or atomic file replacement alone qualifies neither and cannot turn memory into the task/effect ledger.

**Evidence/dependencies:** Existing memory uses process-local locks and file updates; no expected-document-version write contract was established. Needs D03/D05/D12/D14, conflict/audience/correction tests and owner acceptance of the operational behavior. File naming inside the chosen discipline can remain mechanical.

### D12 — Retention, correction and deletion policy

**Question:** Which responsibility/evidence/artifact/memory/audit/session lifetimes and deletion guarantees should the product promise?

**Alternatives:** Coordinated responsibility-unit lifetimes with explicit exceptions for obligations/copies; or record-class lifetimes by sensitivity and purpose with a qualified dependency/derived-copy policy. Both must disclose permitted unresolved-effect/deduplication metadata and cannot promise complete erasure while secretly retaining it.

**Consequences/failure:** Unit policies simplify accounting but may retain data longer than needed; per-class policies reduce unnecessary retention but require stronger reference, correction and restore coordination. Either fails if deletion permits blind resend, leaves undisclosed derived copies, or contradicts promised audit/provider retention. Unresolved effects require explicit policy resolution, not automatic disappearance.

**Evidence/dependencies:** Existing memory, attachments, immutable presentations and file-library/session lifetimes differ. Owner record classes/durations/deletion/backup expectations and external-provider behavior remain unqualified. Depends on D01-D04/D09-D11/D14; technical TTL defaults cannot decide the privacy promise.

### D13 — Supported interfaces, audiences and approval surfaces

**Question:** Which authenticated surfaces/audiences may inspect, control and approve the same responsibility in the initial supported scope?

**Alternatives:** Restrict consequential approvals to qualified first-party surfaces while linked channels have explicit narrower notification/read/control permissions; or qualify exact-action approval separately on each supported linked surface. Both require central identity/action/version/audience binding and revocation.

**Consequences/failure:** Restriction may require switching surfaces for a decision; broader capability increases linking, replay, privacy and stale-command risk. Neither may claim unsupported native mobile/channel parity or a group's message reply as exact-action approval. Desktop/phone continuity and all A-G obligations remain preserved.

**Evidence/dependencies:** Current turn replay, account-scoped channels and UI contracts are seams, not completed G/F qualification. Needs D02/D06/D08/D09, an owner-specified channel/account/audience set, linking/revocation rules and non-admin/stale/forged-message evidence. No transport, channel or provider is selected here.

### D14 — Consistent backup, restore and migration promise

**Question:** What recovery-point/availability trade-off and consistent restore mechanism should the product support?

**Alternatives:** A qualified coordinated backup boundary with explicit dispatch suspension/drain/reconciliation policy; or a qualified live version/watermark/replay backup with explicit reconciliation across linked stores and immutable blobs.

**Consequences/failure:** Coordination can impose downtime and in-flight waiting; live backup adds log/watermark/reference complexity. Both must preserve uncertain effects, reservations, approvals and delivery or expose reconciliation gaps, fence old authority and prevent downgrade/import execution. Missing receipt in an older backup is never proof of no remote effect.

**Evidence/dependencies:** Existing stores/publication have useful narrower primitives, not an integrated demonstrated restore protocol. Depends on D01-D03/D05-D13 and owner recovery-point/time/downtime expectations. Actual multi-record/blob restore, epoch and downgrade tests are missing. No backup product, schedule or storage service is chosen.

## Owner judgment versus later planning details

Decisions above change user promises, authority/consistency, security/dependency boundaries, public interfaces or operations costs. They require owner judgment on the exposed trade-offs; qualification evidence can constrain feasible answers but cannot be represented as owner consent. Candidate version/effect classes can remain blocked without rejecting their whole architecture family.

The register is not a requirement to answer every operational parameter before any later design work. Commit/store/enforcement/placement/transport and corresponding policy/restore mechanisms must be resolved before the affected file-level design can be called implementation-ready. Actual per-owner budgets, quiet-period times, source/channel/account lists, retention durations and grants may remain explicitly required configuration inputs if the design defines their validation and blocks the affected execution when absent. They are still owner policy, not numbers or permissions an implementer may invent. Choosing a required-input contract is distinct from approving the eventual configured values or authorizing live execution.

After those contracts and constraints are selected, naming files/types, organizing helper code within the approved component boundary, formatting, deriving obvious schema/index details needed to enforce approved uniqueness, and enumerating regression fixtures can be resolved during authorized Detailed Implementation planning. That is not permission to introduce a new dependency, move a transaction/security boundary, change a wire contract, invent policy values or weaken a guarantee as a mechanical detail. A detail with multiple materially different architectural answers returns to rule 13 rather than being silently chosen.

No new source/experiment is needed merely to repeat already-recorded observations. A proposed follow-up must identify the actual gap, bounded target/version, question it can answer and whether it needs new authorization (especially runtime/provider effects). Source inspection and a bounded abstract trace remain distinct from deployed qualification and owner acceptance.

## Current recorded state and stop boundary

E-A/E-B/E-C and S-A/S-B/S-C remain unselected, not rejected and unranked. D01-B alone is approved as the governing logical admission policy. D01-A remains a conditional future qualified-backend alternative, not universally rejected. D02-D14 remain unselected. UCI owns responsibility; physical storage, separate services, worker placement, execution platform, transport, enforcing protocol, topology/provider and the complete design remain undecided.

All earlier evidence and closure statuses remain unchanged. No code, migration, infrastructure, runtime acceptance, provider effect, deployment or new experiment is performed here. Detailed Implementation is neither begun nor authorized. Stop at D02's single owner-choice gate; record an answer only when explicitly supplied. If evidence or product constraints are insufficient, retain the open decision rather than treating silence as an answer.
