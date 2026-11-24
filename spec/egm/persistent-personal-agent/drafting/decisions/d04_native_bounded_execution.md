# D04: UCI-native bounded execution

Date: 2026-11-04 (Asia/Calcutta). Status: explicit owner-selected initial formal-design direction, not implementation readiness or qualification. Context commit: `7daaf536bc7e5a43237f5bfb08c343b4598b631b`, branch `work`.

## Explicit owner decision

The owner states:

> I approve **D04 — Option E-A: UCI-native bounded execution** as the initial execution integration strategy to take forward in formal design.

This answers the [D04 gate](../owner_decisions.md#d04--decided-uci-native-bounded-execution). It is an explicit design-direction choice, not a preference inferred from existing code or the embedded ledger. The approved [design bodies](../../../design_draft.md) remain unchanged. This later receipt carries the decision while historical unselected/pending statements remain in their original snapshots.

## Exclusive parent authority and bounded reuse

UCI remains the sole parent authority for responsibility ownership, scope, assignments and attempts, permissions, allowances, approvals, action/effect reconciliation, evidence verification and completion. Current authenticated grants and owner policy remain constraints; a parent or specialist cannot manufacture account/resource authority.

Execution capabilities operate through bounded, UCI-controlled interfaces. Existing tools or infrastructure may be reused only where their actual capabilities can be demonstrated and qualified for the declared version/scope. A name, detected binary, broad headless permission flag or sandbox label is not qualification. Selecting native execution does not give every agent unrestricted tools, credentials, host-shell access or a computer.

## Required formal design and evidence obligations

| Required concern | Continuing obligation; not implemented by this record |
| --- | --- |
| Durable dispatch and attempt recovery | Discover accepted work from canonical state, preserve interrupted/replacement attempts and committed progress, and recover only eligible work under the selected admission/availability contracts |
| Authority envelopes and aggregate allowances | Inherit bounded tools/sources/accounts/workspaces/delegation/output/time/resource authority; account for children, retries, sessions, monitoring and unknown usage at the parent boundary |
| Current-authority handoff, approval/revocation and stale-worker denial | Qualify a non-bypassable current-authority send boundary, exact action/account/payload binding, revocation and denial of both repeated and fresh stale-worker mutations; D06's concrete protocol remains open |
| Structured execution receipts and effect certainty | Preserve typed attempt/action/provider/session correlations, domain/transport errors, consumption and uncertain effects; no blind retry or erased primary/backup evidence |
| Artifact/evidence provenance and verification | Retain source/version/producing-attempt links and checked artifact versions; parent verification, meaningful assurance, delivery and human acceptance remain distinct |
| Interruption, takeover and cleanup | Reconcile before replacement; preserve current scope/control/limits; qualify human takeover/fresh handback, session lifetime, cancellation limits and bounded authorized cleanup |

## Mandatory real isolated-computer scenario C

Scenario C remains required. E-A must demonstrate and qualify genuinely isolated, appropriately controlled computer/browser/terminal/file execution, including credential boundaries, human takeover, reconciliation and cleanup. Mocks, screenshots alone and ordinary host-shell access do not constitute qualification. All other A-G obligations remain as well; U2 cannot stand in for the full platform.

The direction permits reuse of qualified execution infrastructure through UCI's controlled capability boundary. It does not itself choose a computer provider, runtime/image, external platform or credential/handoff arrangement, and it does not waive real isolation evidence merely to keep the architecture labelled native.

## Retained alternatives and limits of the decision

| Alternative | Current retained condition |
| --- | --- |
| E-B: narrow persistent computer adapter | Remains credible if the native approach cannot adequately satisfy computer-session, isolation, lifecycle or security requirements. Not universally rejected or automatically adopted on a runtime error |
| E-C: bounded external execution platform | Remains credible if comparative evidence establishes a material capability, reliability or lifecycle-cost advantage while preserving UCI's exclusive parent authority. Feature count alone is not that evidence |

Both E-B and E-C remain retained, unselected alternatives; neither is universally rejected, qualified or automatically substituted.

E-A is not claimed implemented, qualified, safest, cheapest or universally superior. No comparative result or experimental finding is invented by selecting the design direction. Any future change of strategy needs its explicit scope/owner decision and qualification; retained alternatives are not permission for an authority-expanding fallback.

## Preserved governing decisions and non-selections

[D01-B](d01_independent_admission.md) independent canonical admission, [D02-A](d02_host_dependent_recovery.md) host-dependent persistence/recovery and [D03-B](d03_dedicated_embedded_ledger.md) dedicated embedded ledger remain governing. No database engine, schema, storage layout, worker placement, transport, computer provider, external platform, deployment topology, infrastructure budget or D06 handoff protocol is selected. D03's engine/design/qualification and D06's coupled enforcement obligations remain open and must not be guessed as implementation details.

All five pillars, UCI authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and historical GF-01 through GF-12 retain their evidence/closure statuses. Approved sections, existing receipts/validation records and source/experiment evidence remain unchanged. [D04 validation](../d04_validation.json) records local provenance, preservation, links and scope checks; it is not runtime, platform or native-plugin qualification.

## Next owner gate and stop boundary

The existing register's next primary question is [D05: worker placement and operational lifetime](../owner_decisions.md#d05--worker-placement-and-operational-lifetime). It offers application-host workers versus separately provisioned workers with the already-recorded trade-offs/failure conditions. E-A does not decide that answer. D03/D06 and other coupled decisions remain open whichever placement is later chosen.

Installed `egm-draft` rule 13 requires consequential owner choices without ranking/defaults; Step 5 needs impactful decisions resolved. The register supplies this question order, not a plugin-selected deployment. Only one D05 gate is presented; no response is inferred from silence or this direction approval.

No Detailed Implementation, application coding, migrations, provisioning, provider integration/effects, deployment, runtime qualification or new experiment is started or authorized. Stop for owner review at D05.
