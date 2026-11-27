# H5 hardening review

The review read product candidate `799befb786fd38d5cf17d75e8315de2913bfa735` in the context of the S1 base `1e6881c` and hardening brief `4d816cc`. The H4 checkpoint `470360239` changed documentation only.

**Changes required in backup custody.**

1. A confirmed disposition must preserve every required Practice backup for a current owner. A cut with an unexpectedly missing kept file was accepted and counted as verified. Refuse it before writing either the copy or the inventory.
2. One physical Practice backup may have more than one inventory path. Retirement and dependency checks must recognize the physical file within and across cuts. Preserve verified unrelated cuts.
3. A backup basename can contain an account ID or learner content. Report each listed member by its position in the verified inventory and preserve the role, disposition and keyed owner reference.

The first independent pass reported the custody findings and ended before returning a whole-hardening verdict. Four focused CLI regression cases failed on the candidate as expected. The whole-hardening verdict and the combined logging run require a fresh verification.

### First fix verification

A second reviewer checked `2538d256a79e94af58e5bf6a74d34dab22c6f942`, verified all three custody fixes and ran 16 focused cases. The combined logging and study-review suite returned 550 passed, five failed and 22 skipped on Windows. The failures assert POSIX file modes or create symlinks on this host. The combined notice and schedule logging case passed.

The reviewer found one remaining material lifecycle issue. A graceful close could release the store lock after its grace wait even while an admitted resolver continued. Two ordinary queue cases also lacked a clear distinction between work that had started and work still waiting for a thread. The legacy acknowledgement comment needed to identify the separate counting receipt used for D-6.
