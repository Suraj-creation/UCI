# Corrected-concept re-intake toward the AVEN/UCI Implementation Specification

Date: 2026-11-04. Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. This is a new formal-drafting record; earlier intake, section approvals, owner decisions and evidence are preserved.

## Selected handoff and exact predecessor

The owner explicitly selected:

> 2. Proceed to `egm-draft`.

This answers the separate handoff left pending by [the corrected-concept alignment](../alignments/corrected_step3_2026-11-04.md). The authoritative predecessor is [concepts_brief.md](../concepts_brief.md), exact SHA256 `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c`. Its pending-alignment wording is a preserved snapshot; the later alignment and this selection carry current workflow authority. The file remains unchanged as working-tree bytes; context HEAD is not represented as a commit containing it. No staging, commit or branch change occurs.

The current selection supplies installed `egm-draft` Step 1 consensus to ingest this predecessor and begin the authorized formal work. There is no need to repeat the already answered entry question. It does not approve newly written sections or resolve an architecture choice. The target is **AVEN / UCI — Implementation Specification**, a repository-grounded blueprint built through the prescribed section/owner gates, not an immediate completed specification or implementation authorization.

## Installed workflow and the next section gate

The installed `skills/egm-draft/SKILL.md`, `skills/egm-draft/references/design_doc.md`, shared `resources/execution_instructions.md` and Codex integration govern the work. Artifact location remains [spec/egm/design_draft.md](../../design_draft.md). The workflow says steps may be revisited and requires section review after writing or updating each section in Steps 2-5. Its owner-choice rule 13 reserves consequential multi-option decisions to the owner; no rankings/defaults are inferred.

Overview & Goals, Q1-Q3 and Alternatives Considered already have historical owner approvals. Their entire original body from `## Overview` to EOF is preserved, SHA256 `5b221d7c4ea6f8cba963fd73ac2c911febea50268a33070cd5235d10376dd209`. The changed predecessor requires a focused Step 3 reconciliation; it does not justify rebuilding the Overview or restarting alternatives analysis. The new **Technical Plan reconciliation** is inserted before the frozen body, with separate review status. Its R-01 through R-05 record the formal expression of already approved product contracts rather than new policy choices.

The next gate is approval/revision of that reconciliation. After it, the existing [owner-decision register](owner_decisions.md) still supplies D05 as the next architecture question; D03 engine/physical qualification and D06 remain mandatory coupled dependencies. Step 5 Detailed Implementation remains unstarted and separately gated. Entry consent is not blanket approval of later sections or complete-design acceptance.

## Reconciliation and evidence classification

| Classification | What this pass establishes | What it does not establish |
| --- | --- | --- |
| Owner-approved direction | Exact corrected predecessor; five pillars; UCI authority; D01-B independent admission, D02-A host-dependent recovery, D03-B embedded ledger ownership and D04 E-A direction | Engine, schema, file layout, worker placement, transport, enforcing gateway/protocol, provider, topology or cost policy |
| Required formal correction | Q1's prior paused/cancelled-revision phrase cannot require resume to admit a valid paused revision; admit scope while paused by default and record explicit version-bound resume separately | A new control state, service, owner decision or qualified transaction implementation |
| Clarified formal coverage | Outstanding execution versus ownership, mandatory fresh-effect fencing versus prior handoff, bounded terminal maintenance/reserve and availability distinctions map to R-01 through R-05 and B-LR01 through B-LR04 | Runtime correctness, provider guarantees, acceptance passes or closed historical findings |
| Existing source evidence retained | All 51 local source-file hashes in `technical_validation.json` still match current bytes; earlier bounded observations can be reused with their original scope | A fresh semantic audit of all 51 files or fresh passing experiments/tests |
| Fresh static reads | `deeptutor/app/service.py:112-165` still conditionally reserves interactive submissions; `deeptutor/runtime/coordination/recovery.py:45-103` publishes worker-loss events and fails the turn | Complete parent responsibility admission, automatic parent recovery, qualified external-effect fencing or a production defect reproduced by this pass |
| Unresolved design | D03 physical engine/schema/concurrency/restore; D05 placement; D06 trusted sender/credential containment; remaining D07-D14 policy/interface/operations choices | Authority to choose defaults, silently reduce C, or treat native execution as qualified |

The other earlier Q1/Q2/Q3 evidence remains snapshot-specific, including its abstract traces and selected upstream source observations. No new trace experiment, network research, provider connection, application import/build/test or deployment is performed. Matching source hashes establish continued evidence identity, not implementation of the proposed contracts. [Fresh validation](reintake_corrected_2026-11-04_validation.json) lists actual current reads and checks separately from prior results.

The proposed addendum addresses the already owner-resolved concept discrepancy; it does not override the corrected concept using a new author choice. No additional concept-versus-draft architectural conflict is decided by this pass. Earlier alternatives' unselected checkpoint wording remains historical under the later D03/D04 receipts; retain E-B/E-C and the store alternatives under their actual owner conditions.

## Required specification coverage and dependencies

This register carries the owner's full destination scope into formal drafting. It is coverage planning, not the Step 5 exhaustive file/implementation list, a selected algorithm or a completed specification section.

| Requested engineering area | Existing foundation and required formal coverage | Dependencies and evidence still needed |
| --- | --- | --- |
| Repository/application architecture | Q1-Q2 reuse/extension/gap map; retain learning, chat, identity, memory, artifacts and manual tasks | Current source investigation where decisions need it; justified component ownership, compatibility and regression evidence |
| Canonical ledger | D01/D03; owner/workspace, receipts, idempotency, immutable scope, record versions, transactions and projection repair | Engine/schema/physical support decision, concurrency, durable admission, migration and consistent restore qualification |
| Responsibility lifecycle | Ten states and R-01/R-03/R-04; permitted actors, pause/resume/revision/cancel, assignment/attempt lifetimes and completion guards | Versioned command/concurrency enforcement and A/B/D/G denial/closure evidence |
| Dispatch and authority | Q2/Q3 and R-02; durable intent, claim/fence, exact handoff and uncertainty | D05/D06, scoped credential containment, current-authority rejection, provider certainty and original-effect recovery |
| Specialists and delegation | Q2 effective envelope intersection, escalation, parent verification, reservation accounting | Backend capability qualification, D10 bounds and unknown consumption across children/retries/recovery |
| Execution capabilities | D04 E-A under narrow qualified APIs/services/browser/computer/terminal/files; isolation, takeover and cleanup | D06 credential/egress control, computer/session dependencies and mandatory real scenario C; retained E-B/E-C conditions |
| Persistence and availability | D02-A, Q1/Q3 and R-05; durable history, eligible recovery, stale observations and restore boundary | Qualified storage/concurrency/failure envelope and D14; no automatic HA, uptime or RTO/RPO claim |
| Proactive intelligence | Q3 governed scheduled/event/contextual admission, occurrence/attempt/delivery identity | D09 event equivalence, deduplication, feedback/retry/attention limits and E/F evidence |
| Evidence/artifacts/delivery | Q1/Q3 immutable references, provenance, assurance, audience and independent delivery obligations | D12 retention/correction/deletion and uncertain-send policies; A/D/F artifact/access/reconciliation evidence |
| Interface continuity | Q2/Q3 same responsibility and centrally checked versions, snapshots/freshness/replay | D08/D13; desktop/phone web and separately qualified channels, linking/revocation and G/F evidence |
| Migration/rollout | Opt-in adoption, backward-compatible turn APIs, preserve manual tasks and old evidence | Selected repository/protocol versions, reversible disabling with retained inspection/reconciliation, D14 and regression evidence |
| Verification/operations/roadmap | Existing U2/LOCAL-W and A-G assertions; measurable concurrency/recovery/security/restore criteria and vertical-slice dependencies | Remaining owner gates before a file-complete Step 5 plan; no readiness until mandatory dependencies are resolved or explicitly bounded by owner decision |

The eventual artifact must supply all twelve requested deliverables: coherent specification; component boundaries; lifecycle/authority; canonical data/transactions; execution/effect contracts; recovery/availability; security/threat boundaries; migration/compatibility; requirement-to-test traceability; prioritized dependency/vertical-slice roadmap; outstanding decision register; measurable validation/release criteria. CUJs, critical non-functional risks and final verification structure must follow the actual template. Their detailed design is not fabricated as already complete in this re-intake.

No historical GF-01 through GF-12 obligation is closed. U2, all twenty LOCAL-W checks and A-G retain their actual status. D04 still requires a genuine isolated-computer scenario C with credential boundaries, takeover, reconciliation and cleanup; existing shell tools, source reads and documentation checks do not qualify it.

## Current review boundary

Review [the Technical Plan reconciliation](../../design_draft.md#technical-plan-reconciliation--corrected-concept-section-review-pending). Approval permits continuing to the existing owner-choice process; revisions stay in this section gate. Neither response is inferred from silence. No full implementation specification, Detailed Implementation, application functionality, migration, infrastructure or provider effect is produced by this checkpoint. Historical approved bodies, source study, U2, review outputs, decision receipts and validation reports remain unchanged.
