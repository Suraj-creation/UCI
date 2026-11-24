# Companion implementation amendment 07 — client-only loading and busy-read retry

Date: November 14, 2026. This records amendment A12 to the approved continuation, made during the final fix stage after C6. The original design, plan, 47-file inventory, owner approval and amendments 01–06 remain unchanged.

Unlike amendments 01–06, A12 was not independently reviewed before the edit and has not been individually approved by the owner. It was ruled by the controlling session under the owner's standing instruction for this session that the work may go beyond the written specification where that fixes the product. It is submitted to the whole-companion review and to the owner's delivery review. The loading change is separable: it is `lazy.tsx` plus one import line in each of the three layouts. Commit f62ad903 also contains the unrelated busy-read retry in `access.ts`, so reverting that commit as a whole would remove both.

## A12: one new path

`web/features/companion/lazy.tsx` is created. It is a client-only `next/dynamic` module (server rendering off) that exports `CompanionHost` and `CompanionConversation`. The three layouts that already mount a host — [workspace](../../../../web/app/(workspace)/layout.tsx), [utility](../../../../web/app/(utility)/layout.tsx) and [settings](../../../../web/app/(settings)/settings/layout.tsx), all already in the inventory — change one import line to use it.

Why it was needed: C6 ran the exact `npm run check` for the first time in this delivery. Its performance step failed on six routes because the layouts imported the companion statically, adding about 115 KB of script to every workspace page. The companion draws nothing until a client-side access proof succeeds, so its code is not needed for the first paint. Loaded after hydration, five of the six routes return within their unchanged budgets.

What it does not fix: the reading-session route. Measured on the same Linux production build with offline fonts, that route was 1159 KB against its 1160 KB budget at the commit before Slice 1, 1172 KB after Slice 1, and is 1199 KB now. Only those three route totals were measured on production builds. The split of the remaining growth is an estimate: about 13 KB arrived with Slice 1 and its reviewed corrections and about 27 KB with the companion tasks. An approximate module-level bundle of what the workspace layout imports (a different bundler from the production build, so indicative only) shows the largest contributors as the chat state adapter added in C3 and the Slice 1 responsibilities reader. Both are imported by the layout by approved design; whether part of either could be deferred was not probed. No budget is changed by this amendment. Whether to raise that one budget or to commission a reduction of the reading route is an open owner decision, and until it is made the exact `npm run check` exits non-zero on that row on this build.

## Changes to paths already in the inventory (final fix stage)

- `web/features/companion/access.ts` (C2): the access projection read repeats an HTTP 503 at most twice, after 300 ms and 1 s, and stops at once when aborted. The server's non-blocking account-policy read from Slice 1 is unchanged. Every other failure still fails closed immediately. No command and no other request is repeated.
- `web/tests/companion-access.spec.tsx` (C2, C5): eight regression tests for that retry.
- `spec/web/app.md` (C5) and `spec/web/components-layout.md` (C2): dated additions describing the two changes; earlier bytes are preserved as exact prefixes.

The effective source inventory is **77 paths: 12 creates, 63 modifications and two regenerations**.

All earlier AVEN decisions, scope and authentication boundaries, responsibility and turn protocols, remaining requirements and approval gates remain in force. This amendment approves no relaxed budget, provider call, dependency change, responsibility execution or deployment.

## Whole-review fixes (same day)

The whole-companion review found one important product defect and one missing failure path, both fixed in paths already in the inventory, with regression tests:

- `web/features/companion/access.ts` and `CompanionHost.tsx` (C2): a refocus recheck now hides an accepted companion instead of unmounting it, so an open panel, its typed draft and an active recording survive a refocus that returns the same proof. A different proof still rebuilds the view; a denial or account change still retires it. This matches the approved design's "hide private state during a pending refresh"; the earlier implementation destroyed it.
- `web/features/companion/lazy.tsx` (A12): a failed load resolves to an empty component instead of reaching the page's error boundary.
- The two handoff-dialog buttons are 44 px high.

Dated additions in `spec/web/components-layout.md` and `spec/web/app.md` describe these. The inventory is still 77 paths.
