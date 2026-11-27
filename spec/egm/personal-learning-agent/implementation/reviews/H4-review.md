# H4 review

Fresh reviewer `/root/h4_review` checked `b30d7ede15e0cc48a39f0decb1e05c3cce16341f` against base `faa263892559fbde2af8b08798e250e3fde551d9` for T22 and AC-45/79–81.

**Changes required.**

1. Preserve stored image alternative text as inert visible content. Removing the entire node can erase the question or its accessible context. Practice has no metadata that can decide whether a question depends on a visual asset.
2. Apply the same inert Markdown rules to guided choice labels. The shared answer component otherwise uses the ordinary Practice renderer options. Keep its ordinary Practice default.
3. Strengthen AC-80 by checking the long literal inside the question column and measuring the reminder label hit area and both hour selectors.

Eighteen focused AC-45/81 Vitest cases and seven locale cases passed independently. The reviewer checked the two-question fixture, the simulated Ready fallback that reads the real notice, the separation of open and acknowledgement, and the unchanged process-kill fixture entry point. The parent is running the packaged audit.
