# D06: trusted dispatcher within a qualified UCI process

Date: 2026-11-04. Status: explicit owner-selected trusted-sender architecture direction; concrete design and qualification remain open. Branch: `work`; context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Explicit owner decision and limits

The owner states:

> I select **Option 1 — Trusted dispatcher within a qualified UCI process** for D06.

> The formal design should develop a non-bypassable trusted dispatcher within a qualified UCI process, mediating all admitted mutation-capable credentials and network access for separately provisioned workers and their confined specialist, CLI and computer execution paths.

This answers the [D06 arrangement gate](../owner_decisions.md#d06--enforcing-handoff-and-credential-boundary). It chooses a trusted-sender direction, not a concrete process, API, transaction/handoff protocol, credential arrangement, transport, provider or topology. It does not qualify the current UCI implementation. “Qualified” is a required future condition, not a claim that an existing process already meets it.

The dispatcher remains inside UCI's sole parent authority. D05's separately operated worker lifetime is preserved; D06 does not move workers back into the UI/API lifecycle or select the process hosting the trusted dispatcher. All [D01-B](d01_independent_admission.md), [D02-A](d02_host_dependent_recovery.md), [D03-B](d03_dedicated_embedded_ledger.md), [D04 E-A](d04_native_bounded_execution.md) and [D05](d05_separately_provisioned_workers.md) receipt bytes remain unchanged. Earlier D06-pending wording in them is historical. No new parent authority, required standalone service or external execution platform follows.

## Mandatory qualification conditions

| Condition | Required formal design and acceptance evidence |
| --- | --- |
| Complete mediation | Every admitted mutating route, including separately operated workers and confined specialist, CLI, browser/computer, terminal/file and connected-service paths, passes through the trusted dispatcher. No direct mutation-capable credential, ambient permission or egress bypass is allowed. Qualify the routes actually admitted; do not infer mediation from a sandbox label, initial launch grant or optional tool allowlist. |
| Current canonical authority at effect handoff | The actual effect-sending boundary enforces current canonical authority, scope/control, actor/workspace, lease/fence, exact action, approval, preconditions and reserved allowance. Worker authentication, a cached permission row or an old signed permit does not establish this current authority. |
| Race-safe ordering | The handoff must be ordered safely against pause, cancellation, revision, revocation, replacement and restore epochs. Formal design must establish the concrete serialization/transaction, authority and credential mechanisms. A separate check followed by an unguarded new send is not qualification. No algorithm, clock or packet format is selected by this receipt. |
| Stale new action versus duplicate | Preserve B-LR02: A holds authority, loses it, B acquires current authority, then A attempts a different new mutating action. Reject before provider execution and verify provider effect count does not increase. Test duplicate dispatch/idempotency separately; passing it alone is insufficient. |
| Legitimate in-flight effects | A valid handoff may remain in flight or complete after pause/cancel/revocation/replacement. Preserve original action/effect intent, attempt and reservation; reconcile confirmed effect, failed-without-effect or unknown outcomes and late receipts against those identities. No blind replacement, silent reopening or attribution to a newer attempt follows. Provider lookup/idempotency stays within documented account/action/key scope, retention and retained authority/limits. |
| Unsupported effect class | If complete mediation, race-safe current-authority verification or qualified D03 canonical access cannot be demonstrated, the affected effect class remains unsupported for autonomous mutation. Documenting weakness, cancellation support or idempotency cannot waive this boundary. Expose the limitation rather than use a privileged bypass. |

[The approved lifecycle/security contracts](../../execution_and_security.md) and [B-LR02](../../acceptance_plan.md#b-lr02-stale-worker-new-effect-dispatch) remain the detailed requirements. Limited terminal maintenance is still bounded by retained authority, identity/workspace, original effect/attempt, expiry/revocation, recovery reserve and aggregate limits; reserve exhaustion stops automated maintenance. Nothing here grants additional cleanup, spend or scope.

## D03 and retained sender alternative

D03's physical engine, supported writer/process/host and canonical-access/concurrency/restore boundary remain unqualified design dependencies. An embedded ledger is not assumed safe for shared-filesystem or multi-host access. The chosen sender and separately provisioned workers need authenticated, scoped access through that qualified canonical boundary; this receipt selects neither direct repository access nor an API/transport. Unavailable or stale canonical authority cannot be replaced by a projection or cached local state to authorize a fresh effect.

Retain D06 Option 2, a separately isolated trusted execution gateway/broker, for explicit reconsideration if evidence shows the within-process boundary cannot satisfy complete mediation or the required authority/race guarantees. It is not universally rejected, automatically adopted, or permission to execute an unsupported effect class while evidence is missing. Any reconsideration needs its owner gate and the same qualification obligations.

D02-A remains host-dependent; no continuous availability, HA, uptime, RTO or RPO is promised. E-A remains the selected integration direction; E-B/E-C keep their D04 conditions. Real isolated-computer scenario C is mandatory and unpassed. The five pillars, UCI foundations, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their actual evidence/status. No historical finding is closed.

## Evidence and preservation boundary

The preserved [E3/E4 inspection](../technical_evidence.md#e3-execution-grants-and-specialist-boundaries) identifies real scoped allowlists and narrower execution controls, as well as direct-path, process-environment, sandbox and effect-mapping gaps. The earlier abstract traces assume a serialized handoff; they do not demonstrate one in UCI. This decision does not turn those observations into complete mediation, an exploit result or runtime qualification. No new investigation/experiment is repeated to record the owner's direction.

The full approved formal draft remains SHA256 `9ef5ea508c08e29ff3ec39d05b58054a22f90ab471d50e18f0a0b5dbb7ca4e64`; its reconciliation and original bodies are unchanged. The original decision-register bodies, earlier receipts, source study, U2, reviews and validation records are preserved. [D06 verification](../d06_validation.json) records fresh local identity, link and preservation checks separately from their historical results. No staging, commit or branch/history change occurs; context HEAD is not claimed to contain the approved working-tree changes.

## Next active gate: D07 durable dispatch wakeup mechanism

The existing [dependency register](../owner_decisions.md#d07--durable-dispatch-wakeup-mechanism) supplies D07 as the next single owner choice. Installed `egm-draft` rule 13 requires unranked defensible alternatives with their trade-offs and failure conditions. D07 remains unselected.

**Decision:** How should the separately provisioned workers discover committed eligible work while UCI's canonical responsibility records remain authoritative?

| Option | Mechanism | Trade-offs | Failure conditions and dependencies |
| --- | --- | --- | --- |
| 1. Canonical polling | Workers or an authorized discovery loop inspect qualified canonical dispatch/outbox records through the supported D03 access boundary, then claim eligible work under current canonical controls. Poll frequency, backoff, query/index design and scheduling details remain unselected. | Does not require a separate wakeup transport. Polling introduces load/latency and finite-resource/tuning obligations; no measured performance or cost ranking exists. | Fails if polling omits committed work, treats a read as ownership, uses stale eligibility or exceeds bounds. Requires D03 query/access/concurrency qualification, D05 worker availability and D06 handoff enforcement; retries cannot create duplicate authority or effects. |
| 2. Broker/stream wakeup accelerator | Canonical responsibility/dispatch intent commits first. A broker/stream carries discovery hints; workers re-enter canonical discovery, claim and current-authority enforcement. Qualified durable repair/rediscovery must recover missing wakeups without losing accepted work. No broker product, protocol or deployment is selected. | Can provide an additional notification path while adding publication, authentication, retention/replay, coordinated-failure and operational obligations. No lower-latency or reliability result is assumed. | Fails if a lost notification loses work, duplicate/out-of-order hints create authority/effects, or broker state replaces the ledger. Must handle broker outage and commit/publish gaps using canonical durable intent, and qualify D03/D05/D06 plus the hint/repair boundaries. |

The D07 broker/stream is a wakeup mechanism, distinct from the retained D06 isolated trusted-sender alternative. It cannot hold responsibility or grant action authority, bypass the selected dispatcher, choose D08's command/event transport, or solve unqualified ledger access merely by forwarding a message. Neither option changes D01's canonical accepted bundle and single durable receipt or lets projection/wakeup success decide admission.

Common future evidence must cover commit-before-discovery crashes; worker and authority restarts; duplicate, lost, delayed and stale discovery; one canonical current claim; unchanged admission/dispatch identities; no blind repetition of unknown effects; and revalidation of pause/cancel/revision, grants and reservations. Browser closure and host/dependency unavailability retain D02's distinctions and freshness rules. These are specified obligations, not newly executed tests.

The retained [E2 source record](../technical_evidence.md#e2-coordination-recovery-and-observation) identifies ephemeral coordinator discovery and separate turn/task operations, motivating durable canonical rediscovery. Upstream leased work is a bounded reference, not a selected UCI implementation. Work volume, latency needs, resource limits, poll/repair design and broker support/durability/replay evidence remain missing; source presence alone selects neither option.

No option is preferred or selected. A D07 direction would still require concrete engineering and qualification, not infrastructure provisioning. D03 physical/access/concurrency support, D06 concrete protocol/complete-mediation qualification and D08-D14 remain unresolved. The full Implementation Specification remains incomplete and unapproved. No Detailed Implementation, coding, migration, provisioning, provider connection or deployment starts. Stop at D07 for the owner's explicit decision.
