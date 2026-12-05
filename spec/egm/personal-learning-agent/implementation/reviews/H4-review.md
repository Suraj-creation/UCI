# H4 review

Fresh reviewer `/root/h4_review` checked `b30d7ede15e0cc48a39f0decb1e05c3cce16341f` against base `faa263892559fbde2af8b08798e250e3fde551d9` for T22 and AC-45/79–81.

**Changes required.**

1. Preserve stored image alternative text as inert visible content. Removing the entire node can erase the question or its accessible context. Practice has no metadata that can decide whether a question depends on a visual asset.
2. Apply the same inert Markdown rules to guided choice labels. The shared answer component otherwise uses the ordinary Practice renderer options. Keep its ordinary Practice default.
3. Strengthen AC-80 by checking the long literal inside the question column and measuring the reminder label hit area and both hour selectors.

Eighteen focused AC-45/81 Vitest cases and seven locale cases passed independently. The reviewer checked the two-question fixture, the simulated Ready fallback that reads the real notice, the separation of open and acknowledgement, and the unchanged process-kill fixture entry point. The parent is running the packaged audit.

## Verification

**Product fixes verified** at `799befb786fd38d5cf17d75e8315de2913bfa735` by `/root/h4_verify`. Both renderer paths retain image descriptions. Guided choice labels share the restricted settings and remain selectable. Ordinary Practice retains rendered images and links. The expanded audit measures both widths, the question renderer's own width, and the reminder label, selectors and scheduled controls. Independent serial Vitest passed 78 tests, the locale suite passed seven, and the diff passed the whitespace check.

The packaged native journey passed on `b30d7ede15e0cc48a39f0decb1e05c3cce16341f` with one expected result, zero failures, zero skips and zero flaky tests. It exercised the actual guided Markdown and comparison, the 320 px Ready fallback, the counting open receipt, and the recorded Practice result. The first rebuild of the fixed revision reached static page generation and timed out before Playwright started. The exact fixed-revision browser runs remain qualification evidence to collect. This distinction keeps the earlier pass bound to its own revision.
