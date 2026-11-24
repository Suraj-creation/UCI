# D05: separately provisioned worker lifetime

Date: 2026-11-04. Status: explicit owner-selected placement/lifecycle direction for formal design; not implemented or qualified. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and scope

The owner states:

> I select **Option 2 — Separately provisioned workers** for D05.

> The formal design should develop a separately operated worker lifetime with authenticated access to UCI’s canonical responsibility authority. This is a placement/lifecycle direction only, not approval of a concrete host, transport, gateway, credential scheme, process supervisor, deployment topology or infrastructure provider.

This answers the [D05 question](../owner_decisions.md#d05--worker-placement-and-operational-lifetime) and the two options in the preserved [preceding approval/gate record](../technical_reconciliation_owner_approval.md). It selects a separately operated worker lifetime, not independent responsibility authority, an external agent platform or a new required microservice. The application-host alternative's earlier analysis remains historical evidence; no comparative runtime superiority or universal rejection is invented.

The entire approved formal draft remains byte-identical: SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; reconciliation `f89670afcbf4e6231da6b926ec6d456df09ba35d482482d8532a846eb178ebfd`; original approved body `5b221d7c4ea6f8cba963fd73ac2c911febea50268a33070cd5235d10376dd209`. Earlier pending D05 statements retain their checkpoint meaning; this new receipt and current register metadata carry the later owner decision. Approved working-tree bytes are not claimed contained in context HEAD. No staging, commit or history rewrite occurs.

## Governing placement/lifecycle contract

- Develop workers whose operational lifetime is separately managed from the application/UI lifetime, with authenticated access to the same UCI canonical responsibility authority. Exact hosts, process/supervision and topology remain open.
- UCI remains sole parent authority for admission, scope/control, assignment/attempt ownership, grants, allowances, approvals, effects, assurance and completion. Worker status, projections, local queues and remote sessions cannot supply that authority.
- Canonical dispatch and recovery remain durable obligations. Worker restart/replacement reconstructs eligible work under current identity/workspace, scope/control, grants, reservations and authority; it does not clear pause, cancellation, expiry, unknown effects or consumed budget.
- Separate lifetime can permit progress across a UI/API process interruption only while the actual canonical authority/store, worker host and required qualified dependencies remain available. D02-A stays host-dependent; no continuous execution, HA, uptime, RTO or RPO follows.
- No new autonomous mutating effect may cross handoff without enforceable current-authority verification. Authentication of a worker, a cached permit, idempotency or best-effort cancellation cannot replace this mandatory boundary. D06 remains open.
- A legitimately handed-off effect may complete after stop, revocation or replacement. Retain its original effect intent, action and attempt identity, reservation and certainty; reconcile within retained authority, provider scope/retention and recovery/aggregate limits. No blind replacement or attribution to a newer attempt follows.

## D03 concurrency and canonical-access dependency

[D03-B](d03_dedicated_embedded_ledger.md) still chooses embedded canonical ownership/lifecycle, not an engine or a qualified access topology. D05 does not establish that multiple processes or hosts can safely open the ledger, share a database file, or use a remote filesystem. No direct shared/multi-host access is assumed qualified.

The formal design must explicitly establish the supported writer/process/host boundary, authoritative command/transaction owner, authenticated account/workspace mapping, concurrency and version/fence/reservation enforcement, canonical-access availability, migration/version support, and consistent backup/restore with authority-epoch recovery. A candidate access arrangement must qualify the D01 accepted bundle and current control/dispatch/effect obligations within that boundary before workers may use it. Neither a network API nor direct repository access is selected here; no transport or schema is inferred from the phrase “authenticated access”.

Loss or uncertainty of required canonical authority cannot be bypassed by using a projection or old local state to authorize a fresh effect. Preserve accepted records within the qualified durability boundary, expose freshness/availability honestly, and resume only through the existing eligibility/reconciliation rules. D03 physical engine/access/concurrency qualification remains an implementation-readiness dependency whichever D06 arrangement is later selected.

## Preserved decisions, alternatives and evidence

[D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md) and [D04 E-A](d04_native_bounded_execution.md) remain governing and their receipt bytes are unchanged. Separate native workers do not select E-B/E-C or OpenBot; those retain their owner's conditional dispositions. Real isolated-computer scenario C remains mandatory and unqualified, including credentials, takeover, reconciliation and cleanup.

All five pillars, UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their actual definitions/evidence/status. Earlier source inspections, abstract traces, reviews and validation records remain unchanged. [D05 verification](../d05_validation.json) records current local identity/preservation checks; no experiment, provider effect, runtime qualification or historical closure occurs.

## Next active gate: D06 enforcing handoff and credential boundary

The existing [dependency register](../owner_decisions.md#d06--enforcing-handoff-and-credential-boundary) supplies D06 as the next single architecture question. Installed `egm-draft` rule 13 requires the owner to choose among defensible mechanisms without an author ranking/default. D05 is recorded; neither D06 option below is selected.

**Decision:** Which trusted sender arrangement should the formal design develop to enforce current UCI authority for every admitted new mutating effect?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Trusted dispatcher within a qualified UCI process | A non-bypassable dispatcher mediates mutation-capable account/network access. Separately operated workers and confined specialist/CLI/computer paths submit bounded intents; they cannot send through reusable credentials or an unguarded side path. The process hosting this trusted boundary is not selected here. | Can reuse an existing UCI process/security boundary; requires a complete containment and mediation argument across the capabilities actually admitted. A function call or initial worker grant alone is insufficient. | Fails if any admitted worker/tool/session bypasses mediation, if a stale check permits a later fresh send, or if current canonical authority is unavailable yet a cached permit is accepted. Requires qualified D03 access/concurrency and a concrete serialized handoff design; D05 does not supply either. |
| 2. Separately isolated trusted execution gateway/broker | A distinct isolated sender boundary mediates effectful credentials/network access and accepts scoped authenticated requests only under current canonical authority. Workers cannot mutate through a direct alternative route. | Introduces a distinct sender/security boundary with authentication, protocol/version, availability, observation and recovery obligations. It does not select a service vendor, host, transport, gateway product or credential scheme. | Fails if credentials/direct egress remain available outside the boundary, requests are replayed under stale authority, or the gateway proceeds on unavailable/stale canonical state. Requires qualified D03 access and serialized authorization/handoff, plus isolation and coordinated-failure evidence; the gateway's name alone supplies no guarantee. |

Here “gateway/broker” names the trusted effect-sending boundary, not D07's optional dispatch-wakeup broker; D07 remains a separate unresolved choice.

Both arrangements must define a non-bypassable send-authorizing boundary ordered against pause/cancel/revision, grant revocation, replacement and restore epochs. Check current scope/control, actor/workspace, lease/fence, envelope, exact action/approval/preconditions and reserved allowance at that boundary; a cached row or worker authentication is not current authorization. The concrete serialization/transaction/handoff and credential protocols remain formal-design dependencies. Choosing an arrangement would not by itself qualify their implementation.

Reject a stale worker's **different new mutating action**, with no increase in provider effect count, as required by B-LR02. Test duplicate dispatch separately. Preserve original-attempt reconciliation for earlier legitimate handoffs, including confirmed effect, failed-without-effect and unknown outcomes, provider lookup/idempotency limits, late receipts and unsupported cancellation. Neither option may weaken these requirements; an effect class that cannot enforce them remains unsupported for autonomous mutation.

## Available evidence and qualification gaps for D06

The preserved [E3 execution evidence](../technical_evidence.md#e3-execution-grants-and-specialist-boundaries) shows captured provider allowlists and other scoped checks, not live parent control/fence/allowance verification at every effect. [E4](../technical_evidence.md#e4-sandbox-background-work-and-control) records narrower sandbox, process-environment, MCP retry/result and cancellation boundaries. These bounded static observations identify reuse and gaps; no current UCI end-to-end sender/session is qualified by them. No new investigation or experiment is repeated merely to record D05.

Required later evidence includes containment of every admitted mutation route and credentials; current-version/authority denial under races; exact approval/reservation coupling; original-effect uncertainty at handoff/crash points; restore-safe stale-worker rejection; and real browser/computer/terminal/file takeover and cleanup under C. The existing abstract traces assume a serialized boundary; they do not prove one exists. No source evidence currently establishes one D06 arrangement as safer, cheaper, qualified or universally superior.

D03's supported canonical-access boundary, U3/U6 account/data/credential policy, D05's chosen worker lifetime and the remaining D07-D14 obligations stay explicit. No detailed implementation section, coding, migration, provisioning, provider connection or deployment starts. The full Implementation Specification is neither approved nor implementation-ready. Stop at D06 for the owner's explicit decision.
