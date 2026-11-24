# D09: reusable bounded standing admission alongside narrow grants

Date: 2026-11-05 (Asia/Calcutta). Status: explicit owner-selected capability/admission-scope direction; no policy activated or qualified. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 2 — Also support reusable bounded standing admission** for D09.

> The formal design should support both grants limited to named responsibilities/routines and reusable standing grants covering explicitly allowlisted purposes and sources across matching opportunities.

This answers the [D09 scope gate](../owner_decisions.md#d09--proactive-admission-and-attention-policy). AVEN should identify and admit relevant recurring or contextual work under explicit owner authority without repeated approval for each occurrence already covered by a valid standing grant. Named-responsibility/routine grants remain a supported narrower mechanism; reusable admission does not replace them or make them obsolete.

This is a capability/admission-scope direction only. It creates no default grant, proactive policy, monitoring permission, schedule, source subscription, channel, recipient, attention setting or numeric budget. Activation still requires explicit owner authorization of the actual policy and all applicable permissions/limits. No implementation, configured grant or live autonomous work follows from this documentation receipt.

## Nine mandatory conditions carried into formal design

| Owner condition | Required contract and later evidence |
| --- | --- |
| 1. Explicit, versioned grant | Every standing grant is explicitly owner-authorized and versioned, with inspectable purpose, source/trigger boundaries, permitted outcome/action classes, scope, finite per-use and aggregate limits, expiry and revocation. Missing bounds are not permission for unbounded work. |
| 2. Current matching evidence | Every opportunity demonstrates a valid match against the current grant. Retrieved content, incoming events, model suggestions and historical conversations are data, not authority. A stale policy copy or asserted model match is not a self-grant. |
| 3. No authority expansion | No unrestricted monitoring, unrelated responsibilities, new accounts, unapproved sources or actions outside the grant. Out-of-scope opportunities remain proposals unless separately authorized or explicitly accepted by the owner. |
| 4. Stable semantic opportunity identity | Define and qualify semantic identity/deduplication across overlapping triggers, event redelivery, retries, missed-run recovery and catch-up. An opportunity/occurrence, responsibility admission, execution attempt and notification delivery remain distinct and correlated. A duplicate opportunity cannot create duplicate accepted responsibility or authority. |
| 5. Current eligibility and bounds | Enforce current scope, grant, pause, revocation, expiry, reservation and aggregate-budget checks at the appropriate admission, claim and dispatch boundaries. Revoked or expired grants cannot admit new work. Preserve accepted history, current parent controls and effect uncertainty rather than reset authority or consumption on retry/revision. |
| 6. Admission is not action permission | Standing admission cannot substitute for account/resource permissions, exact-action approval or D06 current-authority enforcement at the trusted dispatcher. Every admitted mutation still needs the applicable current grants, action/approval/preconditions and reserved allowance. |
| 7. Inspectable decisions | Record admission and rejection reasons, grant provenance, matching evidence, usage and remaining limits. Scope inspection/audit to the proper account/workspace/audience; no secret or cross-user content leakage is authorized. |
| 8. Three proactive forms retained | Preserve governed scheduled, authenticated event-driven and existing-goal contextual work. Contextual intelligence outside the current responsibility requires a separately matching standing grant or explicit owner acceptance; attachment to existing work does not silently widen its scope. |
| 9. Separate attention governance | Quiet periods, authorized urgency exceptions, audiences, delivery channels, attention caps and escalation are separately specified and controlled. Notification failure cannot repeat completed work, regenerate its result or create duplicate responsibilities. Unknown delivery follows qualified effect reconciliation rather than blind resend. |

The [existing proactive contract](../../execution_and_security.md#proactive-admission-occurrences-and-attention) remains applicable: bounded monitoring/acquisition, overlap/cooldown/missed-event rules, semantic equivalence across authorized policies, feedback limits, inspection/revocation and separate occurrence/attempt/delivery records. Formal design must specify equivalence/matching rules for the supported trigger/source boundary and prove the intended cases, not claim perfect unrestricted event recognition. Policy revision is not permission to replay all historical events.

Matching a grant does not skip D01's atomic canonical accepted bundle or idempotency. D07 discovery cannot admit work or grant ownership; D08 commands/views do not create a second policy authority. Current execution eligibility and D06 complete mediation remain mandatory even after a valid proactive admission. Preserve original-attempt reconciliation for legitimate in-flight effects, bounded terminal maintenance, finite recovery reserve and no blind retry of unknown effects. Revocation/expiry never erases the existing receipt or effect history.

## Attention, values and qualification remain explicit

No default grants, schedules, quiet hours, urgency criteria, subscriptions, source accounts, recipients or budget values are invented. The owner's actual policy inputs and subsequent design/qualification must establish them before activation. Quiet-period/urgency/audience/attention controls are mandatory but their values are not supplied by this scope decision. D10 allowance policy, D12 retention/correction/deletion and D13 interface/channel qualification remain dependencies.

Required future E/F and recovery evidence includes forged or out-of-scope events; current/stale grant matching; overlapping/semantically duplicate opportunities; retries/missed-run/catch-up; concurrent canonical admission; pause/revocation/expiry races; per-use and grant-aggregate exhaustion; inspectable rejection/provenance; quiet/urgent behavior; and delivery failure without work regeneration or duplicate admission. The [retained cron/delivery evidence](../technical_evidence.md#e4-sandbox-background-work-and-control) supplies narrower source observations, not this complete contract. No policy, test, experiment or provider connection is activated or executed here.

## Preserved baseline

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md), [D06](d06_trusted_uci_dispatcher.md), [D07](d07_canonical_polling.md) and [D08](d08_separate_responsibility_interface.md) remain governing and byte-identical. D03 canonical-access/concurrency/physical support, D06 concrete handoff/complete mediation, D07 polling and D08 interface qualifications remain mandatory and unproven.

The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; the approved reconciliation, original register decision bodies, historical reviews/provenance/validation, U2 and source study are unchanged. [D09 verification](../d09_validation.json) records fresh local identity/preservation/link checks rather than presenting old checks as newly run. Context HEAD is not claimed to contain these working-tree artifacts; no staging, commit or branch/history change occurs.

The five pillars, UCI foundations and sole parent authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their actual definitions/evidence/status. Real isolated-computer scenario C remains mandatory and unpassed. No continuous availability, runtime qualification, independent/Goldfish review or historical closure is claimed.

## Next active gate: D10 finite allowance scope and unknown cost

The existing [D10 register entry](../owner_decisions.md#d10--finite-allowance-scope-and-unknown-cost-policy) supplies the next single owner choice under installed `egm-draft` rule 13. D10 remains unselected. **D09's finite per-use and standing-grant aggregate limits are mandatory in both options.** This gate asks whether to add an explicit account-wide aggregate ceiling across concurrent responsibilities; it does not ask to remove the already approved grant bounds.

**Decision:** Should the initial design enforce required parent/grant limits under existing account/resource policy, or additionally enforce a shared-account aggregate ceiling across concurrent responsibilities?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Parent/grant limits under existing account/resource policy | Enforce hard limits per responsibility plus D09 per-use/standing-grant aggregates, honoring existing account/resource rules. This choice adds no new cross-responsibility account ceiling beyond those policies. | Keeps new enforcement centered on accepted parents and applicable grants. It does not itself bound the sum of unrelated responsibilities or multiple grants; existing account/provider constraints must not be advertised as a new qualified ledger-wide cap. | Fails if children/retries evade parent or grant limits, uncertain spend is refunded without evidence, or the product claims an account-wide cap it cannot enforce. Requires qualified reservations/settlement and accounting across the supported concurrent workers. |
| 2. Also enforce an explicit shared-account aggregate ceiling | Retain the same mandatory parent/grant limits and additionally reserve/settle against a shared account/resource ceiling across concurrent responsibilities charged to that qualified scope. Account/resource/payer mappings must be specified; no billing identity is model-selected. | Bounds an additional aggregate exposure across parents. Adds shared reservation, contention, exhaustion, allocation/oversight and recovery obligations; one parent's reservations can affect the eligibility of others. No numeric ceiling or allocation algorithm is chosen here. | Fails if concurrent workers oversubscribe the account, mismap ownership, lose or double-settle reservations, or release unknown consumption prematurely. Requires D03 concurrency/transaction support, inspectable denial and qualified usage/cost upper bounds as well as the parent/grant controls. |

Both retain whole-parent accounting across children, retries, monitoring, polling, sessions/computer uptime, artifacts and delivery. Atomically reserve qualifying worst-case permitted consumption before dispatch and settle actual usage without treating unknown external cost as zero. Crashed/expired/replaced workers do not refund spend or reset allowances; reconcile their held reservations. No child may replenish itself or create a new parent to evade limits.

Both require a finite recovery reserve within the parent total. Exhaustion stops new calls/automated maintenance under the existing contract while preserving receipts, uncertainty and an actionable unresolved obligation. A missing limit, missing current pricing for a claimed hard spend cap or absent qualifying upper bound blocks dispatch rather than fabricating a monetary guarantee. A budget stop cannot turn partial/unknown work into successful completion.

The preserved [budget contract](../../execution_and_security.md#budget-and-bounded-delegation) and [source evidence](../technical_evidence.md#e3-execution-grants-and-specialist-boundaries) distinguish current narrower turn/process limits from the proposed canonical accounting. No existing counter or source-level guard proves cross-parent enforcement. Future evidence must cover multi-worker reservation races, parent/grant/account conservation and idempotent settlement, unknown usage, late receipts, retries/recovery and exhaustion under the chosen scope. No such test is performed here.

Neither D10 option is preferred or selected. Money/token/time/concurrency/retry/byte/attention ceilings, production values, pricing/usage support, unknown-cost escalation and account-scope mapping remain explicit owner/design inputs, not illustrative U2 defaults. D03/D06/D07/D08 qualification and D10-D14 remain open. The full Implementation Specification remains incomplete and unapproved; no Detailed Implementation, policy activation, coding, migration, provisioning, provider connection or deployment starts. Stop at D10 for the owner's explicit decision.
