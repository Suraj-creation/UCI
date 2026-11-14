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

**The exact `npm run check` does not pass.** Its fast checks and the production build pass. `perf:check` fails on one row: the reading-session route measures 1199 KB against an unchanged 1160 KB budget. That route measured 1159 KB before any AVEN work and 1172 KB after Slice 1.

## Decisions for the owner

1. **Reading-session route budget.** Raise that one budget, or commission a reduction of the route. The rest of the growth comes from approved layout-level code: the chat state adapter and the Slice 1 responsibilities reader. Whether part of it can be deferred was not probed.
2. **Amendment 07.** Approve or revert `lazy.tsx` and the busy-read retry. Reverting the loading change re-fails five route budgets.
3. **Parked residuals.** All are minor, and none crosses an account or starts media, a send or speech:
   - While an access recheck is pending (after the window regains focus):
     - the hidden panel still responds to Escape;
     - focus is restored to the panel even if the user moved it;
     - an active recording or playback continues, unreachable, until the recheck settles. Recording is capped at 60 s, and the recheck read has no timeout.
   - A recheck or verify that exhausts its busy retries withdraws the companion, and with it the draft, until the next focus or navigation.
   - If the conversation module fails to load, the launcher disappears on click and nothing replaces it.
   - The voice routes answer a momentary lock with "configuration changed".
   - A pre-existing `localStorage` key, `dt:chat:capability-config:<session id>`, is not scoped by account. It dates from 2026-09-01 and the companion does not use it.
   - Four C1/C4 contracts were edited in place rather than appended.
   - Smaller test and documentation gaps are listed in the results record and private reviews.
4. **Environment.** Decide whether this Linux / Chrome 153 evidence suffices, or whether C5, C6 and the final fixes must also be qualified on the pinned Windows toolchain.

## Private evidence

The private SDD records (briefs, reports, reviews, logs, before-snapshots, gates and the ruling ledger) live under `.superpowers/sdd/`, which is not tracked. To make the cloud work portable:
- `continuation_evidence_delta_2026-11-14.zip` contains every file added or changed since `continuation_evidence_2026-11-13.zip`: 601 added, 2 changed.
- `continuation_evidence_delta_manifest_2026-11-14.json` lists every file's hash.
- To restore, extract the 2026-11-13 archive first, then this one over it.

The ledger in the archive carries one ruling line more than the results record. That line is the final residual-adjudication ruling, written after the results were frozen; its substance is decision 3 above.
