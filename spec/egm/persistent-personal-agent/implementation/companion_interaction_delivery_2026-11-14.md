# Companion interaction — delivery record

Date: November 14, 2026. Branch `work`. This record closes the implementation of the approved companion continuation (C1–C6) and stops at the owner's delivery review. It authorises no merge, deployment, production activation, responsibility execution or next slice.

## What was delivered

One accountable coworker presence inside the existing app, on top of the preserved Slice 1 responsibility ledger:

- A launcher on eligible pages. On Utility and Settings pages it offers a handoff to the conversation. On workspace pages it opens a panel bound to the page's own conversation.
- In the panel the user can:
  - type a draft, or explicitly **Record**, then **Finish**, giving a transcript that stays editable before any send;
  - choose a model and explicitly **Send**;
  - **Cancel** a running reply, or **Play** the bound completed reply aloud;
  - open the conversation itself or the tracked responsibilities.
- There is one `ChatRuntimeProvider`, with no second transport and no persisted companion state. Nothing records, sends or speaks unless the user asks.
- Every action requires a fresh access proof for the same account and workspace. An account switch, workspace change, capability loss, foreign modal or navigation withdraws any work in flight before it is written.

The approved design, plan, owner approval and amendments 01–06 govern. Amendment 07 adds one path beyond the approved 76: `web/features/companion/lazy.tsx` (client-only loading), plus a bounded retry of a busy access read. It was ruled by the controlling session and has **not** been approved by the owner.

## How it was verified

| Gate | Outcome |
| --- | --- |
| C1–C4 | Implemented and independently reviewed in earlier sessions on the owner's Windows machine; completion gates in the private evidence. |
| C5 workspace panel | Independent review, one fix round, same-reviewer re-review: APPROVED. |
| C6 qualification | Independent review, three fix rounds, each re-reviewed: APPROVED at task level. |
| Whole-companion review | Two fresh independent reviewers, split by lens. Lens A covered product, authority and cross-task seams; lens B covered preservation, contracts, evidence, inventory and performance. One final fix dispatch followed (commits `4c9fe88b` and `0519b796`), then a scoped re-review by both reviewers: **APPROVED WITH RESIDUALS** on both lenses, 0 Critical, 0 Important. |

The evidence is in [the results record](companion_interaction_results.md): commands, counts, log and screenshot hashes, the ruling ledger, and the provenance of each piece of evidence.

The final browser evidence ran at `0519b796` in a Linux cloud container, on Chrome for Testing 153.0.8010.12 under Playwright 1.57.0 with offline fonts:
- The companion browser phase passed twice in a row on desktop and Pixel 7.
- The original responsibility browser phase passed.
- The storage, HTTP and model groups passed.

This is **not** the pinned Chromium 143 or the Windows qualification.

**Update 2026-11-15:** after this record was first written, the owner asked for the remaining work to be completed. Every route budget now passes and the exact `npm run check` exits 0. See the 2026-11-15 section below and the addendum in the results record.

## Completed after the first delivery stop (2026-11-15)

| Former open decision | Outcome |
| --- | --- |
| Reading-session route budget | Fixed without changing any budget: the reading companion now loads its session viewer drawer lazily, as `/chat` and mastery already did. The route measures 1086 KB against 1160 KB. The exact `npm run check` passes (exit 0). |
| Parked residuals | Fixed, with regression tests that fail on the old code: the refocus recheck has a deadline and retries transient faults while hidden; Escape and focus behave correctly while hidden; a failed conversation-module load offers the conversation; guarded voice reports an unreadable policy as unavailable (503), not as changed; the chat page's stored capability form is kept per account. An auth-status failure during a recheck still retires the view, because that is the app-wide fail-closed identity boundary. |
| Review | Fresh independent review, one fix round, then **APPROVED**. |

Re-verified at `2fca465b`:
- the exact full check (exit 0);
- the companion browser phase twice;
- the original responsibility browser phase;
- the HTTP and storage groups;
- the API tests. Seven environmental failures remain in the partner channel-schema tests (optional `telegram` / `slack_sdk` not installed), unrelated to this delivery.

## Still for the owner

1. **Amendment 07** (`web/features/companion/lazy.tsx` and the busy-read retry) is still not individually approved. It remains necessary: without it, four other route budgets fail.
2. **Environment.** All evidence for C5, C6 and the later fixes is from the Linux container on Chrome for Testing 153, not the pinned Windows toolchain. Decide whether that suffices.
3. **Small accepted minors**, none of which crosses accounts or starts media, a send or speech:
   - Escape edge cases bounded to the hidden window;
   - the chat capability form is not reset on a direct account flip inside a mounted page;
   - a few unit-test gaps;
   - four C1/C4 contracts were edited in place rather than appended.
4. **Merge and deployment.** Nothing has been merged or deployed; `work` is ready for your review.

## Private evidence

The private SDD records (briefs, reports, reviews, logs, before-snapshots, gates and the ruling ledger) live under `.superpowers/sdd/`, which is not tracked. To make the cloud work portable:
- `continuation_evidence_delta_2026-11-14.zip` contains every file added or changed since `continuation_evidence_2026-11-13.zip`: 601 added, 2 changed.
- `continuation_evidence_delta_manifest_2026-11-14.json` lists every file's hash.
- To restore, extract the 2026-11-13 archive first, then this one over it.

The ledger in the archive carries one ruling line more than the results record. That line is the final residual-adjudication ruling, written after the results were frozen; its substance is decision 3 above.
