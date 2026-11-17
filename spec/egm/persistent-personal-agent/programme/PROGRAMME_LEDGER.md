# AVEN programme ledger

Last updated: 2026-11-17 (N4 implementation and Windows fake-path verification). Branch `work`. This ledger records status and sequencing only; it replaces neither owner decisions nor linked evidence. Historical results remain historical; broader qualification blockers are explicit.

## 1. Current state

| Item | Status | Evidence |
| --- | --- | --- |
| Checkout | `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`, branch `work`; recovered by safe fast-forward from `9e441321e` to remote `c6d126c07` before N3 fixes | [N3 results](../implementation/slice_03_results.md) |
| Slice 1, responsibility tracking | Implemented; whole-slice review and correction review **approved**, 0 open load-bearing findings | [results](../implementation/slice_01_results.md); private `slice-01-final-fix1-review-2026-11-12.md` |
| Companion C1–C6 | Implemented; independently reviewed and approved; exact `npm run check` passes at `2fca465b` | [delivery record](../implementation/companion_interaction_delivery_2026-11-14.md) |
| Slice 2 (N2) | Implemented and reviewed synthetic handoff; no real execution | [results](../implementation/slice_02_results.md) |
| Slice 3 (N3) | Implementation, independent fix review, contracts and results complete; Linux qualification deferred by owner; companion browser gate failed | [results](../implementation/slice_03_results.md) |
| N4 trusted fake effects | Implemented and independently reviewed; Windows native17/17 and browser2/2 pass; broader frontend/legacy qualification blockers remain | [N4 results](../implementation/slice_04_results.md), [source review](../implementation/slice_04_implementation_review_2026-11-16.md) |
| N5–N9 and operations | **Not implemented**; N5 is next for design, with its own dependencies and owner decisions | §3–4 |
| Evidence recovery | All five continuation/Slice 2/Slice 3 archives are tracked and CRC-verified; extracted `.superpowers/` evidence stays ignored | [N3 results](../implementation/slice_03_results.md) |

Open owner items carried from the companion delivery, none of which blocks the next design:

1. Amendment 07 (`web/features/companion/lazy.tsx` and the busy-read retry) is not individually approved.
2. Companion evidence for C5, C6 and later fixes is from Linux and Chrome for Testing 153, not the pinned Windows toolchain.
3. A small set of accepted minor issues.
4. No merge or deployment has happened.

## 2. Governing constraints (navigation only)

D01–D14 and their follow-ups govern and are not reopened: one canonical parent authority; one deployment-wide SQLite ledger owned by one process; workers never open storage; stop-confirmed single-host recovery; one arbitration boundary `G`; no network call inside a ledger transaction; unknown effects stay unknown; bounded specialist envelopes; one learned-memory write owner; shared account ceilings; HTTP commands and reads plus SSE changes as the public responsibility interface; coordinated backup and restore. Records: [`drafting/decisions/`](../drafting/decisions/), [`drafting/owner_decisions.md`](../drafting/owner_decisions.md).

## 3. Capability status

Status values: **Done** (implemented, reviewed, evidence recorded), **Designed** (reviewed plan awaiting approval), **Not started**.

| Capability | Requirements | Status | Slice |
| --- | --- | --- | --- |
| Responsibility admission, controls, receipts, history | CAP-01, LOCAL-W01/02, D01/D03/D08 | Done (tracking only) | Slice 1 |
| Chat-and-voice interaction surface | CAP-08 (web only) | Done | Companion |
| Failure-case fixture catalogue | feeds B, B-LR01–04, D, E | Research artefact written 2026-11-15 | N1 |
| Planner handoff: worker claim, attempt, checkpoint, recovery (synthetic) | CAP-01/04, LOCAL-W06–W09/W11 (canonical half), B-LR01/03 display, D03/D05/D07 | **Implemented**; backend independently reviewed (0 critical, 0 important open); awaiting owner inspection | Slice 2 (N2) — [results](../implementation/slice_02_results.md) |
| Whole-parent accounting and reservations | D10, LOCAL-W12, GF-06 | **Implementation complete**; A–F independently reviewed with 0 open production findings; Linux qualification deferred by owner; companion browser regression remains open | N3 — [results](../implementation/slice_03_results.md) |
| Effect intent, exact-action approval, unknown-outcome reconciliation | CAP-06, D, B-LR02/04, D06/D13 | **Implemented fake/native slice**,0 open Critical/Important/Minor source findings; qualified scope and blockers recorded, no production/live-provider claim | N4 — [results](../implementation/slice_04_results.md) |
| Research assignments, evidence, challenge, artifacts (U2) | CAP-03, A, LOCAL-W13–W18/W20 | Not started | N5 |
| Isolated computer, browser, files, takeover | CAP-05, C | Not started | N8 |
| Proactive schedules, events, attention | CAP-07, E, D09 | Not started | N6 |
| Governed memory and artifact lifecycle | D11/D12, GF-08 | Not started | N7 |
| Authenticated multi-surface continuity | CAP-08, G, D13 | Not started | N9 |
| Backup, restore, monitoring, rollout | D14, OPS rows | Not started | Operations |

Acceptance scenarios A–G: all remain **not run** as whole scenarios. Only the narrow Slice 1 assertions listed in the [acceptance plan delta](../acceptance_plan.md#slice-1-implementation-delta--2026-11-12) have real evidence.

## 4. Dependency-ordered roadmap

Each slice follows the Slice 1 pattern: design, independent review, exact-plan owner approval, separate coding go-ahead, implementation with tests first, independent implementation review, results record. The order below is the working sequence, not an approval.

| Order | Slice | Depends on | Owner gates expected |
| --- | --- | --- | --- |
| 1 | N1 fixture catalogue | none | none (research) |
| 2 | Slice 2 (N2) synthetic planner handoff | Slice 1 | private worker channel; worker credential; stop evidence; parent state while planning; fixture limits |
| 3 | N3 accounting | Slice 2 | ceiling scope and numeric policy inputs |
| 4 | N4 effect path on a fake provider | Slice 2, N3 | D06 final ordering; D13 operation matrix |
| 5 | N5 research and U2 | Slice 2, N3 | model provider, spend cap, public-web egress |
| 6 | N6 occurrences and delivery | Slice 2, N3 | monitoring scope (D09) |
| 7 | N7 governed memory | Slice 2 | privacy and retention promises |
| 8 | N8 isolated computer | N4 | provider, image, supervisor, egress boundary |
| 9 | N9 surfaces | N4, N6 | surface and audience set |
| 10 | Operations and rollout | all | release boundary |

## 5. Reference repositories

| Repository | Research pin | Upstream HEAD on 2026-11-15 | Change since pin |
| --- | --- | --- | --- |
| OpenDots | `46eaf96c9e38` | `0e706ab3686f` | README only |
| OpenMuse | `a4944f4c471d` | `7771e2db03a4` | Renamed to OpenFuse with legacy-name fallbacks; no change to claim, lease, approval or receipt behaviour |
| OpenDuet | `edb912666beb` | `b32ec102d5ca` | README and onboarding text only |

Detail: [research/2026-11-15](../research/2026-11-15/README.md). The 2026-11-13 [capability synthesis](../research/2026-11-13/capability-synthesis.md) remains the capability map.

## 6. Open owner gates

| Gate | Where | State |
| --- | --- | --- |
| Slice 2 design decisions S2-D1 to S2-D4 | [receipt](../implementation/slice_02_owner_decisions_2026-11-15.md) | **Decided 2026-11-15** (all four as recommended) |
| S2-D5 fixture limits | [Slice 2 design](../implementation/slice_02_planner_handoff_design_2026-11-15.md) | Decided with the plan |
| Slice 2 coding go-ahead | owner instruction in session, 2026-11-15 | Given; plan not separately reviewed by owner instruction |
| Slice 2 delivery inspection | [results](../implementation/slice_02_results.md) | Awaiting owner; fixture limits already confirmed by S3-D3 |
| S3-D1 payer scope, S3-D2 fresh-only levels, S3-D3 fixture numbers | [receipt](../implementation/slice_03_owner_decisions_2026-11-15.md) | Decided 2026-11-15; unchanged |
| N3 resumption, review fixes, records and push on `work` | owner-supplied resumption brief, 2026-11-16 | Authorized; no N4 work |
| N3 execution environment | owner instruction, 2026-11-16: continue on this machine, change later | Decided: finish/deliver on Windows now; defer Linux qualification, without waiving it |
| N3 final Linux process/browser qualification | [results](../implementation/slice_03_results.md) | Deferred by owner; Linux-only gates NOT RUN |
| Companion browser regression gate | [results](../implementation/slice_03_results.md) | Open: two login/launcher failures on this Windows run; cause unresolved |
| N4 D06/D13/recovery policy | [S4-D1–D3](../implementation/slice_04_owner_decisions_2026-11-16.md) | Resolved: guarded approve-and-run, per-action native approval, eight protected inside48 |
| Next slice N5 design | roadmap | Not started; model/provider/spend/egress and inherited qualification dependencies remain open |
| Companion amendment 07, environment sufficiency, merge | companion delivery record | Awaiting owner |

## 7. Log

- 2026-11-15: ledger created. Private evidence restored locally. Upstream pins rechecked. N1 catalogue and Slice 2 design drafted. No product code changed.
- 2026-11-15: Slice 2 design independently reviewed twice (reject, then approve with changes); revision 3 written. Owner selected S2-D1 to S2-D4 as recommended.
- 2026-11-15: Slice 2 implemented in nine tasks (`6b73759..c14d7ce`), with real-process and browser evidence, an independent backend review and a fix round. Results recorded.

- 2026-11-16: safely recovered remote `work` from clean `9e441321e` to `c6d126c07` (53 commits); all five evidence archives CRC-verified/restored; no prior-provider agent session resumed or partial tracked fix work present.
- 2026-11-16: N3 A–F fixes implemented at `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2`; setup constraint/copy, bounded capacity evidence, original-instance final reporting, payer excess CHECK, pin refusal and verifier receipt/closure checks reconciled with contracts/inventory H061–H069. Fresh independent fix review: 0 open Critical/Important/Minor production findings; its additional recovered-claim identity issue was fixed and re-verified.
- 2026-11-16: controller full responsibility/architecture: 688 passed, 23 skipped, 9 failed; API: 1,133 passed, 23 skipped, 11 failed. All failure selectors reproduced on the recovered base in bounded subset comparisons. Architecture OK; import-linter 5 kept/0 broken; contracts check passes. Post-commit focused N3 check: 40 passed.
- 2026-11-16: exact full `npm run check` passes with 2 Vitest workers / 3,072 MiB Node heap: Node 1,338; Vitest 1,274 in 179 files; lint 0 errors; build and every unchanged route budget pass (`/co-writer` 317/320 KB, root shell 295/390 KB). Initial resource-exhausted attempt is separately recorded as aborted.
- 2026-11-16: seven required harness phase attempts recorded separately: handoff fails in model group (107 passed/1 skipped/6 failed); accounting 43 passed/1 failed; accounting-process NOT RUN (Linux); original browser passes 2/2; companion-browser fails 2/2 at login/launcher (unresolved); handoff-browser and accounting-browser NOT RUN (Linux). Owned process cleanup verified.
- 2026-11-16: corrected independent numerical oracle rerun by controller over 285 seeds/28,500 nominal iterations: zero violations/discovery disagreement; tamper probe refuses three alterations and opens unchanged control. Original fuzzer's ineffective discovery assertion is explicitly corrected, not retrospectively claimed valid.
- 2026-11-16: [N3 results](../implementation/slice_03_results.md) and refreshed [handoff](../implementation/SESSION_HANDOFF_2026-11-16.md) record all counts, provenance, limits and residuals. Owner instructed: "for now do over this machine later i will change"; deliver now on Windows, Linux qualification deferred. N3 implementation/records are complete under that deferral; full qualification is not claimed. N4 is next planned only, not started. AVEN still executes no real user work (`waiting / execution_unavailable`, `execution_supported=false`).


## 8. N4 resumption — 2026-11-16 (qualification in progress)

The owner's N4 mandate and [S4-D1–D3 receipt](../implementation/slice_04_owner_decisions_2026-11-16.md) supersede the older table's “N4 not started” status. The choices are guarded native approve-and-run, exact approval for every supported fake message/document, and eight recovery units protected inside payer48. Work stays on `work` from `a4b251ec2`; reviewed design documents were committed at `7bd35d0af` before implementation.

The bounded fake-effect vertical slice, original-operation recovery, combined N3/N4 accounting, selected-parent current/historical native UI and Windows-native process/browser harness are implemented. [Results](../implementation/slice_04_results.md) owns all intermediate failures, exact final-source gates, source-review closure and delivery identifiers. Source-review clearance is conditional on the complete gates. Native and UI regressions preserve failed earlier runs; no previous-version pass is relabelled as final-tree evidence. The observed Windows lazy-import process and typed no-apply503 recovery path are concrete in-progress corrections.

Owner policy selection is complete; engineering corrections within that selected boundary do not require another policy round. Linux-only qualification remains deferred by the owner, not waived or passed. Prior companion login/launcher/release and operations/restore/hardware boundaries remain open. Parent lifecycle stays tracking-only and N4 exercises only the fixed fake receiver; N5 is not started.

## N4 verified implementation closeout — 2026-11-17

This dated entry supersedes the earlier N4 in-progress status, while retaining historical failures. The selected fake-provider path is implemented in commits `7efcc03080cad3e6790d4808cce1a8e92d7368db` and `4b1c6f1315db29d4d3f7dba9f560dce99b5f97b4`. Current85-file source-set `c13c8c5a4364c0bba835c7d39e2386928c861e6d18f81905f7efbeb1be258ebf` has independent source approval with0 open Critical/Important/Minor findings. Exact outcomes and boundaries are in [N4 results](../implementation/slice_04_results.md).

All130 N4-file cases pass inside the full backend run; public `effects`113/113, Windows native17/17 and desktop/Pixel7 browser2/2 pass. Existing interface/DDL/turn hashes, architecture/imports, lint/localization, production build and all unchanged budgets pass. Full backend832/23 skipped/9 failed and API1,133/23 skipped/11 failed retain all baseline-reproduced Windows/optional failures. Exact full npm checks remain failed, last1,317 pass/1 unresolved settings-test timeout; separate stages are not relabelled a full pass. Legacy lifecycle browser and companion qualification also retain their actual failures. Linux-only qualification is deferred, not waived.

The offline native-to-fake-effect diagnostic passed. Exactly one authorized Azure SDK request returned HTTP400 before producing a draft; retries were disabled and no second request was made. No live product provider, real user effect, N5–N9, merge or deployment was activated. Parent lifecycle remains `waiting / execution_unavailable`, `execution_supported=false`. Individual N4 acceptance IDs and the broader COMP01 blocker are recorded without closing whole A–G scenarios or real-provider requirements.


### Observed N4 delivery — 2026-11-17

Source and verification records were normally pushed to `origin/work` through `be42e5d8c21e68281a2f426df8d6c82f30336833`; remote/local/upstream equality and a clean working tree were observed at2026-11-17T03:45:36Z. This documentation-only receipt retains all qualification blockers and changes no executable source. N5–N9, main merge and deployment remain unstarted.
