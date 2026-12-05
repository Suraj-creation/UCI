# D07: canonical polling for committed-work discovery

Date: 2026-11-04. Status: explicit owner-selected discovery direction for formal design; implementation and qualification remain open. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 1 — Canonical polling** for D07.

> The formal design should develop canonical polling for discovery of committed eligible work by separately provisioned workers through the supported D03 canonical-access boundary.

This answers the [D07 gate](../owner_decisions.md#d07--durable-dispatch-wakeup-mechanism). It selects a discovery direction, not a polling interval, query/index design, scheduler, engine, schema, transport or deployment detail. It does not qualify existing UCI discovery, claim or dispatch behavior. Canonical polling does not establish worker ownership or authorize an effect merely because a record was returned.

The receipt supplements the preserved D01-B through D06 decisions; none is rewritten. The complete approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`. Earlier D07-pending statements are historical snapshots; this new receipt and current register metadata carry the later owner choice. Approved working-tree artifacts are not claimed contained in context HEAD. No staging, commit or history change occurs.

## Governing discovery and eligibility contract

Canonical responsibility and dispatch records remain authoritative. Separately provisioned workers discover committed eligible work through the **supported, qualified D03 canonical-access boundary**. A query, scan result, timer callback, local cache or discovery event is neither a claim nor a permission grant. Workers claim work under current canonical controls, and every admitted mutating effect still passes through the D06 trusted UCI dispatcher under its current-authority requirements.

Preserve current scope/control, pause, cancellation, revision, grants, reservations and fencing checks. A discovered record cannot clear an owner pause, revive cancelled/expired/ineligible work, use an obsolete revision or reset consumption. Repeated or stale discovery preserves the original responsibility/dispatch identity; it cannot create duplicate ownership, new accepted work or duplicate provider effects. A prior claim does not bypass the separate current-authority handoff.

Restart discovery reconstructs eligible work and outstanding obligations from committed canonical records, rather than relying on browser subscriptions or an ephemeral process/coordinator index. Across qualified worker, application and authority interruptions, committed eligible work must remain discoverable. When required authority/storage/host dependencies are unavailable, do not claim progress or authorize from stale observations; recover and revalidate when they return. Physical host/storage loss beyond the qualified persistence/restore boundary remains governed by D03/D14, not an unconditional survival or availability promise.

Preserve original effect intent, action, attempt, reservation and uncertainty for legitimately handed-off operations. Rediscovery is not permission to repeat an unknown effect. Reconcile within qualified provider lookup/idempotency scope and retention, current grants and recovery/aggregate limits before a safe retry/replacement. Terminal limited maintenance remains separately bounded and does not reopen forward work.

## Required design and later qualification

| Area | Required specification and evidence; no value/mechanism selected here |
| --- | --- |
| Bounded polling load and resources | Define supported query/scan volume, concurrency, per-query/result/resource limits, empty-poll behavior and applicable accounting. Measure under the declared support boundary; do not infer production defaults from U2 fixture values. Shared resource policy and D10 remain open. |
| Discovery latency, backoff and scheduling | State measurable discovery expectations, backoff and scheduling behavior, including idle/busy/error/outage conditions. Choose and qualify tuning later; no interval, scheduler, priority policy, index or SLA is supplied by this decision. |
| Concurrent discovery and claims | Multiple workers may observe the same eligible record, but current canonical claim/version/fence controls establish the qualified owner. Demonstrate race-safe refusal of stale or competing authority and D06 stale-new-effect rejection. Discovery cannot become a parallel lease authority. |
| Interruption and rediscovery | Exercise commit-before-discovery, worker/application/authority restart, lost ephemeral indexes, repeated/stale results and recovery from unavailable canonical access. Retain the original accepted identity, committed checkpoints and attempts. No accepted work is lost merely because its former worker or view ended. |
| Current eligibility and effect safety | Revalidate current scope/control, pause/cancel/revision, grants, reservations and fencing at the appropriate claim/handoff boundaries. Preserve B-LR01 through B-LR04; distinguish discovery/ownership/dispatch, duplicate requests and an old worker's different fresh action. Unknown effects cannot be blindly resent. |

These are required future design/acceptance assertions, not executed tests. They do not select a database algorithm, timer library, transport, authority clock, query shape or host layout. D03 physical/access/concurrency qualification and D06 concrete handoff/complete-mediation qualification remain mandatory. Unsupported or unavailable access/enforcement cannot be bypassed by polling the underlying file or giving workers direct credentials.

## Retained alternative and preserved obligations

Retain broker/stream wakeup acceleration for explicit reconsideration if measured workload or operational evidence demonstrates a material need. It is not universally rejected, an automatic fallback, or proof of a comparative cost/latency result. Any reconsideration needs its owner gate and must retain canonical durable intent/discovery, identity and D06 enforcement. No broker is provisioned or selected.

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md), [D05](d05_separately_provisioned_workers.md) and [D06](d06_trusted_uci_dispatcher.md) remain governing and byte-identical. UCI remains sole parent authority; all five pillars, existing foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 keep their actual definitions/evidence/status. Real isolated-computer C remains required and unpassed. No continuous availability or runtime qualification is claimed.

The preserved [E2 record](../technical_evidence.md#e2-coordination-recovery-and-observation) explains the gap between turn/coordinator discovery and canonical responsibility recovery. It is bounded static evidence; it does not qualify a polling implementation or settle load/latency. [Current verification](../d07_validation.json) records new local decision/preservation checks separately from historical reports. No new source experiment, network investigation, application test/build/import, provider connection or implementation is performed to record this choice.

## Next active gate: D08 responsibility command/event transport

The existing [D08 register entry](../owner_decisions.md#d08--responsibility-commandevent-transport) supplies the next single owner question. Installed `egm-draft` rule 13 requires defensible alternatives without a default/ranking. D08 remains unselected.

**Decision:** Should responsibility operations extend a versioned existing command/event surface, or use a separate linked responsibility API/change stream?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Extend a qualified existing versioned surface | Add explicitly versioned responsibility command/event mappings to the existing surface, with parent/scope/record/action identities and durable dispositions. Preserve turn semantics and old clients; do not insert parent states into existing turn-status fields and assume compatibility. | Reuses existing transport/client command correlation and continuity seams. Adds version/capability negotiation, schema/parser and regression obligations to that surface. Exact wire shapes, versions and endpoints remain unselected. | Fails if old parsers/clients break, turn and parent identities are conflated, a transport ACK is treated as canonical acceptance/effect confirmation, or stale/replayed commands bypass current controls. Requires D01/D03 semantics, scoped access, D13 supported surfaces and compatibility/recovery/security evidence. |
| 2. Separate linked responsibility API/change stream | Expose responsibility-specific commands, durable dispositions, snapshots and changes through a separately versioned surface, linked to existing conversations/views under the same canonical identity and authorization. This need not be a separate service. | Gives the responsibility contract a distinct interface/version boundary. Adds client routing/linking, snapshot/cursor/replay, access enforcement and cross-surface consistency obligations. No API style, protocol, endpoint or deployment is chosen. | Fails if it creates a second authority/identity, weakens permissions, loses control/delivery correlations or applies stale decisions during reconnect. Requires the same D01/D03 controls and D13 qualification, plus proof that linked views converge without re-admission or competing ownership. |

Both must authenticate actor/account/workspace from trusted identity, preserve one responsibility and its versions/history across supported interfaces, reject obsolete scope/action/control commands, and distinguish transport receipt from durable canonical disposition. A lost reply is not proof the command failed; recover its disposition through the same qualified identity before repeating a consequential request. ACKs, subscriptions and replay cursors cannot grant execution authority or certify completion.

Both must expose scoped snapshots/changes, plan/results/artifact versions, pending decisions, last meaningful checkpoint and observation freshness without confusing parent `running` with current worker ownership or progress. Existing learning/chat/manual-task behavior stays compatible. Desktop/phone continuity and separately governed channel/native qualification remain under G/D13; neither transport direction automatically qualifies an interface or approval surface.

D07 governs internal committed-work discovery, not a user-interface change stream or a message broker. D08 cannot replace canonical polling with a wakeup system, grant direct ledger/credential access, bypass D06, or settle D03's supported worker-to-canonical access binding merely by naming an API. Where boundaries share code or a transport, current authority, scoping and durable semantics still require explicit qualification.

The preserved [E6 inspection](../technical_evidence.md#e6-interfaces-and-scoped-result-access) identifies existing defined turn command/event shapes, command IDs, ACK matching, duplicate suppression and replay/gap handling as reuse candidates. Those mechanisms do not establish parent action/scope commands or qualify responsibility transport. Evidence still needed includes old/new client/version behavior, lost/duplicate/out-of-order commands and replies, snapshot/change gaps, current-version approval/control denial, account/link revocation and cross-user denial. Neither option has been comparatively qualified by this decision.

D03 physical/access/concurrency qualification, D06 concrete handoff/complete mediation and D08-D14 remain unresolved. No D08 option is preferred or selected. The full Implementation Specification remains incomplete and unapproved; no Detailed Implementation, coding, migration, provisioning, provider connection or deployment starts. Stop at D08 for the owner's explicit decision.
