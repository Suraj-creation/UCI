# Remaining owner decisions and next EGM gate

Date: 2026-11-04. Status: D01-B admission, D02-A availability, D03-B ledger arrangement and D04 E-A initial execution direction approved; D05 is the single active gate. D03 engine/design/qualification and D06 handoff remain open. [Section approval](alternatives_owner_approval.md), [D01](decisions/d01_independent_admission.md), [D02](decisions/d02_host_dependent_recovery.md), [D03](decisions/d03_dedicated_embedded_ledger.md), [D04](decisions/d04_native_bounded_execution.md), [approved draft](../../design_draft.md), [current verification](d04_validation.json).

## Source of truth and decision procedure

The approved Q1-Q3 Technical Plan and Alternatives Considered at `bc852c5f3732ece97c522bac6397c145ccd9e561` remain unchanged. Later explicit D01-D04 receipts govern admission, availability, ledger arrangement and the E-A initial execution direction. They are owner addenda, not rewrites of approved bodies or evidence of implementation readiness/qualification. No engine, worker, provider, transport or D06 protocol is inferred. Installed `egm-draft` rule 13 requires owner-choice gates; Step 5 remains separately unauthorized and needs impactful decisions resolved.

The next primary gate is **D05 only**, using the existing worker-placement/lifetime question below. D01/D02, D03's arrangement and D04's E-A direction are decided. D03 engine/schema/configuration/concurrency/restore qualification and D06 handoff remain open; D05-D14 are not simultaneous requests. E-A does not determine worker placement. These coupled choices still block implementation-ready planning. IDs/order are administrative rather than plugin-prescribed infrastructure choices. Preserved earlier entries retain their recorded dependency/selection wording; later receipts/current state identify the owner addenda. Silence is not consent.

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

### D02 — Decided: host-dependent persistence and recovery

**Question presented:** Which execution-availability promise should the initial supported design target: host-dependent persistent/recoverable work, or provisioned browser/device-independent continuous execution within a qualified operating boundary?

**Owner decision:** Option 1, D02-A, is approved for the initial supported design. [The decision receipt](decisions/d02_host_dependent_recovery.md) records qualified persistence of accepted work, progress/evidence/attempts/controls/consumption; progress only with available host/dependencies; truthful last-observed state/freshness/checkpoints; canonical discovery and effect reconciliation; and current scope/grant/control/reservation/authority revalidation before dispatch. Browser/device closure alone does not cancel accepted responsibility or imply stopped execution while its host remains available.

**Retained alternative:** D02-B provisioned continuous execution remains a possible future capability, not the initial promise and not universally rejected. D02-A permits background work, schedules/proactivity, separate worker processes and persistent computer sessions while qualified hosts/dependencies are available. It promises no outage-time progress, provisioned HA, unconditional uptime, RTO or RPO. It selects no storage, service, worker, platform, provider, topology or infrastructure budget.

| Option | Product promise and consequences | Failure/qualification boundary |
| --- | --- | --- |
| D02-A: host-dependent persistence and recovery | Promise persistent records and eligible recovery/progress when the configured execution host/dependencies are available; disclose that host sleep/outage prevents progress | Fails the promise if accepted work is lost inside its qualified persistence boundary, stop states are cleared on return, or stale/unreachable observations look like confirmed progress. It does not promise continuous execution |
| D02-B: provisioned continuous execution | Design additionally targets progress without the user's browser/device remaining open, using explicitly provisioned and operated infrastructure within a stated qualified boundary | Adds availability, dependency, operations, cost and privacy requirements. The host/store/worker arrangement must demonstrate the stated operating promise; this is not unconditional uptime or permission to provision anything now |

Availability levels A (persistent history), B (recoverable execution) and C (provisioned continuous availability) are distinct from acceptance scenarios A-G. Scenario C's actual isolated computer test remains required, as do all other retained obligations. D02-A is the explicit initial promise; D02-B is retained for future decision/qualification, not ranked as universally inferior or rejected.

**Scope of the decision:** Product/operating promise only. No physical database, separate service, worker placement/process, execution platform, hosting provider, transport or topology is selected. First users, private-resource permissions, exact operating targets and data/host placement remain open. Host-dependent recovery does not imply local-only data or application-process-only workers; those remain separate decisions.

**Evidence/dependencies:** Existing scope/coordination mechanisms and Q3's A/B/C distinction support the questions, not an SLA. Owner inputs still needed: first users, private-resource access, availability objectives, acceptable host/data placement and operating limits. Actual storage/host failure and restore evidence is missing. This constrains D03-D06 and D14.

**Current recorded choice:** D02-A, explicitly supplied by the owner; not evidence of existing runtime qualification. Host return must never automatically resume paused, cancelled, expired or otherwise ineligible work. D01-B and its canonical-only dispatch rule remain unchanged. The next active decision is D03.

### D03 — Arrangement decided: dedicated embedded ledger

**Question presented:** Which canonical repository arrangement should be taken forward for design and qualification under D01-B and D02-A?

**Owner decision:** Option 2, D03-B, is approved as the distinct canonical embedded repository ownership/lifecycle boundary for continued formal design. [The D03 receipt](decisions/d03_dedicated_embedded_ledger.md) names all required authoritative records and design obligations. It implements D01-B's admission policy as a required contract, not as code or a qualification result. D02-A remains the initial availability promise.

The ledger may be co-located with the existing UCI application/execution host; no separate service/server/broker or independent deployment is required. No concrete engine, schema, file layout/path, SQLite configuration, worker placement, execution platform, provider, topology or infrastructure budget is selected. The comparison table below remains a record of the choices presented; current dispositions follow it.

| Gate option | Mechanism and implications | Failure/qualification boundary |
| --- | --- | --- |
| D03-A: reuse a qualified existing scoped SQLite repository | Co-locate new canonical responsibility records/transactions in eligible existing scoped SQLite storage; reuse transaction/scoping machinery but share file, migration, backup and lifecycle boundaries | Must implement D01-B's complete canonical bundle and independent projection repair. Same-file storage must not make conversation success a required admission condition or let conversation cleanup erase responsibility; unsupported backend combinations must be explicit |
| D03-B: dedicated embedded responsibility ledger | Give canonical responsibility its own embedded transactional repository and lifecycle, with conversation/card projections across supported backends; no separate service is inherently required | Must qualify the actual engine, per-owner/workspace identity, concurrency, backup/restore and projection reconciliation. Logical separation without atomic admission/outbox or reliable repair does not meet D01-B |
| D03-C: qualified transactional server-backed repository | Use authenticated scoped server-side commands for canonical multi-record atomicity/version/authority, with independently repaired conversation/card views; adds server/schema/network/operations dependencies | Ordinary client read/update calls are not qualification. Actual server commands, durability, access, restore epochs and failure/unknown-commit behavior must be established; host dependence is not an HA promise |

**Current dispositions:** D03-B is the explicit selected arrangement direction, still unqualified and engine-unspecified. D03-A/existing scoped SQLite remains credible for future explicit reconsideration if it can meet the same ownership/transaction/recovery/lifecycle contract with materially less complexity. D03-C/server-backed storage remains a possible future arrangement if qualified shared-host/multi-worker/concurrency/durability/operations requirements justify it; it is neither assumed necessary nor qualified. Neither alternative is universally rejected. Historical S-A/S-B/S-C labels combined ownership and placement dimensions; this decision selects the dedicated embedded realization, not a database brand or all possible S-B implementations.

All three must preserve D01-B regardless of physical location: atomically commit canonical admission/dispatch/projection intents, then reconcile views without allowing them to supply authority. Co-location is not joint admission. A future joint-admission backend variant still needs its own explicit choice and qualification; no option silently selects it. D02-A permits a server dependency or separate workers without selecting either.

**Evidence already available:** Q1/E1 records concrete SQLite transaction primitives and current client-side PocketBase limits; Q1/Q3 record the canonical transaction/outbox, version/fence and restore requirements. These are static reads at their documented commit, not proof of a complete candidate or deployed server hooks. They are reused rather than reinvestigated here.

**Missing decisions/evidence:** Concrete embedded engine, schema/configuration/physical layout, supported conversation-backend/host and multi-process access combinations, transaction/authority operations, storage durability, version migration, consistent backup/restore and recovery epochs remain unresolved or unqualified. D01-B/D02-A constrain them; U4 and D05/D14 remain open. These are explicit D03 follow-ups, not mechanical engine guesses to leave to an implementer. No A-G result or permission for migrations/provisioning/runtime qualification follows.

**Current recorded choice:** D03-B arrangement only, explicitly supplied by the owner. The D03 follow-ups above remain open. E-A/E-B/E-C are unselected/unranked/not rejected. D01-A's joint-admission variant remains conditional and is not selected by retaining D03-A as a storage alternative. The next primary gate is D04; Detailed Implementation stays unstarted.

### D04 — Decided: UCI-native bounded execution

**Question presented:** Which execution integration strategy should the formal design take forward under D01-B, D02-A and the dedicated embedded D03-B ledger, subject to capability and enforcement qualification?

**Owner decision:** E-A, UCI-native bounded execution, is the initial direction for continued formal design. [The D04 receipt](decisions/d04_native_bounded_execution.md) records UCI's exclusive parent authority, bounded controlled interfaces, qualification-dependent reuse, all required design concerns and mandatory real isolated-computer scenario C. This is not an implemented/qualified capability, a safety/cost ranking or complete-design approval. D01-B, D02-A and D03-B remain governing.

| Option | Mechanism and implications | Failure/qualification boundary |
| --- | --- | --- |
| E-A: UCI-native bounded execution | Adapt current engine, scoped tools, research, subagent/sandbox and artifact seams behind UCI's canonical ledger; preserves current product integration but requires missing parent dispatch/allowance/effect/attempt contracts | Fails the declared scope if any required path bypasses current authority, loses attempt/effect uncertainty, weakens scope/store guarantees or cannot supply required qualified computer/control behavior |
| E-B: UCI with a narrow persistent computer adapter | Retain UCI planning/responsibility/approval/assurance and add qualified bounded browser/terminal/file sessions; adds identity, credentials/egress/isolation, takeover, export, expiry/cleanup and split-failure operations | Fails if direct computer/CLI/network access bypasses UCI authority, owner/session mappings leak, or required stop/reconciliation/persistence/cleanup cannot be qualified. A persistent computer does not itself own the outcome |
| E-C: UCI with a bounded external execution platform | Use a versioned adapter to map bounded remote jobs, grants, decisions, usage, effects, artifacts and controls into UCI; can reuse platform mechanisms but adds authority/protocol/data/service/operations mappings | Fails if the platform independently accepts/completes the parent, retains unbounded authority, loses attempts/receipts/accounting, or cannot expose enforceable scoped operations and outputs. More capabilities alone do not qualify it |

**Current dispositions:** E-A is explicitly owner-selected as the initial design direction, not assumed best or qualified. E-B remains credible if native execution cannot adequately meet computer-session/isolation/lifecycle/security requirements. E-C remains credible if comparative evidence demonstrates material capability/reliability/lifecycle-cost advantage while preserving UCI's exclusive parent authority. Neither is universally rejected or automatically adopted as a fallback. The earlier comparison rows remain as presented; no provider, harness/runtime, computer image, credential protocol or worker placement is selected by this direction.

**Consequences/failure:** E-A adds responsibility/enforcement work around existing seams; E-B adds computer/session/isolation/cleanup and split-failure work; E-C adds remote identity/authority/protocol/data/service mappings. Any fails for unmediated required effects, competing parent authority, missing retained evidence/limits or unsupported agreed capabilities. A concrete effect class may stay blocked without rejecting the whole strategy.

**Evidence/dependencies:** Existing tools, allowlists, immutable artifacts and pinned upstream patterns support comparison only. Common U2/A-G results, real computer isolation, full integration/operating costs and service/account/data terms remain missing. Depends on D01-D03, D06 and the actual computer/resource need; no provider/platform is chosen by section approval.

**Dependency and scope note:** D03's arrangement is approved but its concrete engine/schema/storage and qualification follow-ups are unresolved; D06's enforcing handoff remains open. E-A is a direction through common canonical contracts, not proof of those dependencies. Before implementation-ready planning, every chosen binding must satisfy them. Remote work is no workaround for canonical authority unavailability, and legitimate handoffs can finish late; D02-A remains host-dependent. **Current recorded choice:** E-A, explicitly supplied by the owner, as initial formal-design direction only. The next gate is D05 worker placement/lifetime, whose existing alternatives remain unchanged. No Detailed Implementation, code, integration, provisioning or qualification is authorized.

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

E-A is the explicit initial execution design direction, not implemented/qualified or claimed safest/cheapest/universally superior. E-B/E-C remain credible retained alternatives under the D04 conditions, not universally rejected. D01-B, D02-A and D03-B remain governing; their retained alternatives keep their recorded status. D03 engine/schema/storage/concurrency/qualification follow-ups, D05-D14 and especially D06's handoff remain open. No worker placement, concrete database engine, transport, computer provider/external platform, topology, infrastructure budget or complete-design approval is inferred. Scenario C remains mandatory; no mock/screenshot/ordinary host shell qualifies it.

All earlier evidence and closure statuses remain unchanged. No code, migration, infrastructure, runtime acceptance, provider effect, deployment or new experiment is performed here. Detailed Implementation is neither begun nor authorized. Stop at D05's single owner-choice gate; record an answer only when explicitly supplied. If evidence or product constraints are insufficient, retain the open decision rather than treating silence as an answer.
