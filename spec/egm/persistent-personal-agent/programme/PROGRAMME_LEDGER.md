# AVEN programme ledger

Last updated: 2026-11-15 (after Slice 2). Branch `work`. This ledger is the running status of the whole remaining AVEN programme. It records status and sequencing only. It approves nothing, and it does not replace the decision receipts, plans or results it links to. Update it by dated edit at each milestone; historical documents are not rewritten.

## 1. Current state

| Item | Status | Evidence |
| --- | --- | --- |
| Checkout | `/home/user/UCI` (cloud clone of `DeepTutor-work`), branch `work`, level with `origin/work` at `700a234` when this ledger was written | `git status`, `git rev-parse` on 2026-11-15 |
| Slice 1, responsibility tracking | Implemented; whole-slice review and correction review **approved**, 0 open load-bearing findings | [results](../implementation/slice_01_results.md); private `slice-01-final-fix1-review-2026-11-12.md` |
| Companion C1–C6 | Implemented; independently reviewed and approved; exact `npm run check` passes at `2fca465b` | [delivery record](../implementation/companion_interaction_delivery_2026-11-14.md) |
| Everything else | **Not implemented** (see §3) | — |
| Private evidence | Restorable from three committed archives in `implementation/` (extract in date order) | delivery record, "Private evidence" |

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
| Whole-parent accounting and reservations | D10, LOCAL-W12, GF-06 | Not started | N3 |
| Effect intent, exact-action approval, unknown-outcome reconciliation | CAP-06, D, B-LR02/04, D06/D13 | Not started | N4 |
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
| Slice 2 delivery inspection; S2-D5 confirmation | [results](../implementation/slice_02_results.md) | Awaiting owner |
| Next slice (N3 accounting) design | roadmap | Not started |
| Companion amendment 07, environment sufficiency, merge | companion delivery record | Awaiting owner |

## 7. Log

- 2026-11-15: ledger created. Private evidence restored locally. Upstream pins rechecked. N1 catalogue and Slice 2 design drafted. No product code changed.
- 2026-11-15: Slice 2 design independently reviewed twice (reject, then approve with changes); revision 3 written. Owner selected S2-D1 to S2-D4 as recommended.
- 2026-11-15: Slice 2 implemented in nine tasks (`6b73759..c14d7ce`), with real-process and browser evidence, an independent backend review and a fix round. Results recorded.
