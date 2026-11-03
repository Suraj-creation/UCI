# D02: host-dependent persistence and recovery

Date: 2026-11-04 (Asia/Calcutta). Status: explicitly approved initial design promise; not implemented/qualified behavior. Context commit: `d48c77df1c4131998080e23af871103a11c2b26d`, branch `work`.

## Explicit owner decision

The owner states:

> **D02 decision: Option 1 — Host-dependent persistence and recovery.**
>
> I approve host-dependent persistence and recovery as the execution-availability promise for AVEN's initial supported design.
>
> The product must preserve accepted responsibilities, committed progress, evidence, attempts, control decisions and applicable consumption across interruptions within the explicitly qualified persistence and recovery boundary.

This decision answers D02-A in [the decision register](../owner_decisions.md#d02--decided-host-dependent-persistence-and-recovery). It is a product/operating promise, not a choice of physical architecture or a qualification result. The approved [design section bodies](../../../design_draft.md) and [D01-B decision](d01_independent_admission.md) remain unchanged; this is a later owner addendum.

## Normative initial availability contract

| Condition | Required design behavior |
| --- | --- |
| Accepted work within its qualified persistence boundary | Preserve accepted responsibility, committed progress/checkpoints, evidence, attempts, control decisions, applicable consumption and other committed canonical obligations |
| Host and required dependencies available | Eligible bounded execution may progress under current canonical scope/control/grants/reservations/authority; D01-B alone supplies admission and dispatch eligibility |
| Browser/device view closes while execution host remains available | Do not cancel accepted responsibility, discard it, or infer that execution stopped merely because its view disconnected |
| Host or required dependency unavailable | Do not claim forward progress. Preserve committed canonical responsibility/evidence within the qualified durability boundary; an interface that remains reachable shows last observed state, observation freshness, last meaningful checkpoint and execution availability |
| Host/dependencies return | Discover eligible work from canonical records, reconcile uncertain external effects before retry/replacement, and revalidate current scope, grants, control state, reservations and authority before any dispatch |
| Paused, cancelled, expired or otherwise ineligible work | Never automatically resume it on restart/host return. Retain stop/expiry and uncertainty; require the existing explicit authorization/eligibility rules |

Closing a browser/view is not a canonical cancellation event. If the same device also hosts execution and actually becomes unavailable, it is the host/dependency rule that explains lack of progress, not loss of responsibility or a conversation ending. An unreachable interface cannot promise to display new authoritative state; reachable views must identify stale/unknown observations rather than fabricate a live heartbeat or checkpoint.

Expiry is an eligibility constraint, not an additional parent lifecycle state. No expired scope/deadline/grant/authority may be silently revived. An expired worker lease must not be reused; recovery may establish a new attempt/authority only when the canonical work itself remains eligible and all required checks/reconciliation succeed. This retains the approved lifecycle and recovery distinction rather than treating worker replacement as permission to resume expired work.

## Capabilities allowed within the promise

The owner expressly permits background execution, scheduled work, proactive routines, separate worker processes and persistent computer sessions while their qualified host and dependencies are available. D02-A is not a restriction to interactive chat, one application coroutine, local-only data or one process. It changes no inherited envelope, permission, budget, exact-action approval or parent verification requirement.

All existing A-G acceptance obligations remain. Availability levels A/B/C describe persistence, recoverability and provisioned continuous availability; they are not the acceptance scenario labels. In particular, actual isolated-computer scenario C is neither removed nor passed by this decision. U2 is still the first evaluation, not proof of the full platform.

## Explicit non-promises and retained future capability

The initial promise does not include forward execution during host/dependency outages, provisioned high availability, unconditional uptime, a recovery-time objective or a recovery-point objective. Qualification and explicit owner decisions are required before making such claims. A canonical record or source-level lease function alone does not prove the durability/recovery boundary.

D02-B provisioned continuous execution is retained as a possible future capability. It is not the initial supported availability promise and is not universally rejected. No infrastructure is provisioned, and no future capability is assumed to be qualified or authorized, by recording this option's status.

## Unselected physical architecture and preserved decisions

No database, storage topology, separate service, worker placement, execution platform, provider, deployment architecture, transport or infrastructure budget is selected. A server-backed repository can be a dependency of a host-dependent design without implying an HA promise; an embedded ledger does not itself qualify durable recovery. Those are later explicit choices and evidence requirements.

D01-B remains the governing independent canonical admission contract, including the atomic accepted bundle and durable projection intents. Projection success cannot supply dispatch authority; failure/delay cannot lose, duplicate, revoke or complete accepted work. Joint admission remains only a conditional future explicitly chosen/qualified backend variant. The D01 receipt and earlier approval/verification records are not rewritten.

All five pillars, UCI authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their prior evidence and closure status. The physical execution/store alternative records remain unselected, unranked and not rejected.

## Verification and next boundary

[D02 verification](../d02_validation.json) records local decision/provenance, links and byte-preservation checks. Existing source inspections, experiments and runtime qualification are not rerun. No implementation, migrations, infrastructure/provider effects, deployment, new independent review or A-G/GF closure occurs here.

The next active gate is [D03: canonical repository arrangement](../owner_decisions.md#d03--active-gate-canonical-repository-arrangement), following the existing dependency register under installed `egm-draft` rule 13. Its options must all satisfy D01-B and D02-A. Preparing that gate selects no repository or downstream architecture. Stop for the owner's explicit choice; Detailed Implementation remains unstarted and separately unauthorized.
