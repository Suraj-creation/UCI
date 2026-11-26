# B3R review: account-wide OD-17 ceiling in the ledger (T4 rework)

- Reviewer: independent goldfish reviewer (fresh context)
- Commits: `295a25db82e841f607d9adea13ad5dfb2bfe6583..0aabb251a1b12dc1fcfd57924f6e980ed2437926`
- Files: `deeptutor/services/responsibility/study_review_ledger.py`, `tests/responsibility/test_study_review_ledger.py`, `implementation/S1_IMPLEMENTATION_NOTES.md`
- Date: 2026-11-26

## Verdict

**Approve.** The ceiling is now summed by `owner_id` across every workspace in the deployment's single store (`study-reviews-v1.sqlite3` under the owner home, `owner.py:306-318`). It is enforced inside the `BEGIN IMMEDIATE` reservation transaction. The refusal reason is decided in that transaction, in the order §8.2 gives: `lost`, `duplicate`, `budget_exhausted`. The order matches the brief (OD-17), OWNER_DECISIONS OD-17 (clarified), FIRST_SLICE §8.2 and the T4 Do text. The ledger tests cover the ledger part of AC-65. Committed callers keep their boolean behaviour. I found no blocker or major issue. The four minor findings below are follow-ups.

## Method

1. Read the brief's OD-17 section, FIRST_SLICE §8.2 (the "Reservation over the account ceiling" row), the T4 Do/Done text, AC-48, AC-54 and AC-65, OWNER_DECISIONS OD-17 (original and clarified), and the B2 and B3R sections of the implementation notes, including "Superseded deviations".
2. Read the full diff, `_transaction`, `_lookup`, `_active`, `operator_counts`, `retire_expired`, `erase_account` and the schema. Checked which code paths delete `study_review_usage` or `study_review_items` rows. Retirement keeps the item row and its `owner_id`, and only account erasure deletes usage, so retiring a review does not reset the allowance. Erasure resets it, which is expected because the account is gone.
3. Checked the callers. The committed `app/study_review.py` (HEAD) calls only `reserve_usage` as a boolean, at lines 431 and 454. `operator_counts` and `reserved_tokens_24h` are used only by uncommitted B4 code. No spec, web or committed code reads `members_at_ceiling`.
4. Constructed interleavings:
   - Two workspaces of one account reserve concurrently at `ceiling - 3072`. `BEGIN IMMEDIATE` serialises the sum-check-insert, so only one succeeds.
   - A stale lease meets an exhausted budget: `lost` wins.
   - A duplicate meets an exhausted budget: `duplicate` wins.
   - A lease whose phase moved on: `lost`.
   - Dropping `ON CONFLICT DO NOTHING` is safe because the duplicate `SELECT` and the `INSERT` share the write lock, and the primary key still backs them.
5. Ran the tests, the architecture check and lint against a clean export of `0aabb25` (`git archive` into the scratchpad; I confirmed that `deeptutor` was imported from the export) and against the working tree, which carries the uncommitted B4 files.

### Commands and results

| Command | Result |
| --- | --- |
| `export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_checks.py tests/responsibility/test_study_review_guidance.py tests/responsibility/test_study_review_notices.py -q -p no:cacheprovider` (clean export of `0aabb25`) | 210 passed |
| Same command, working tree (with uncommitted B4 files) | 210 passed |
| `timeout 300 python -m pytest tests/responsibility/test_study_review_execution.py -q -p no:cacheprovider` (export of `0aabb25`: committed callers) | 26 passed |
| Same, working tree (uncommitted B4) | 54 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `timeout 300 lint-imports` | 5 kept, 0 broken |
| `ruff check` on both changed Python files | All checks passed |
| `ruff format --check` on the test file, at `295a25db` and at `0aabb25` | Flagged at both commits, so the issue predates B3R. Deviation 5 is confirmed. |
| `EXPLAIN QUERY PLAN` of `_reserved_tokens` | `SCAN u`, then PK lookups on attempts and items (see m1) |

## Conformance

| Requirement (brief / §8.2 / AC-65 ledger part) | Status |
| --- | --- |
| Sum every reservation of `owner_id` in the store, any workspace, any enrollment, `reserved_at > now-86400`, held included | Met (`_reserved_tokens`) |
| Refusal in the reservation transaction; `> 61,440` refused, `== 61,440` allowed | Met; the existing one-token-over test still passes |
| Reason order `lost` → `duplicate` → `budget_exhausted`, decided in the transaction | Met (`reserve_usage_result`) |
| Two workspaces share one allowance; refused in either workspace | `test_two_workspaces_of_one_account_draw_from_one_allowance` |
| Another account independent | `test_another_account_has_its_own_allowance` |
| Held reservation counts until it leaves the window, then a reservation succeeds | `test_the_rolling_cutoff_frees_the_account_allowance_in_every_workspace` (rows are `fenced_no_effect`, unsettled); `test_held_and_settled_reservations_both_count_until_they_leave_the_window` |
| Stale lease `lost`, duplicate `duplicate` at the ceiling | `test_budget_exhaustion_is_distinguishable_from_a_stale_lease`; `test_a_duplicate_at_the_ceiling_is_a_duplicate_not_a_budget_refusal` |
| Operator spend reports accounts, not pairs | `test_operator_spend_counts_accounts_not_workspace_pairs`. The test discriminates: under the old per-pair grouping it would read 1, not 2. |
| Workspace-scoped data, eligibility and notices unchanged; attended tutoring outside the ceiling | Unchanged. `study_review_usage` is written only by `reserve_usage_result`. The loop part belongs to T7. |

## Deviations

1. **`reserve_usage_result` added; `reserve_usage` keeps `bool`.** Justified and conservative. The two methods share one transaction, so there is no second read. FIRST_SLICE T4 says "`reserve_usage` … reports its refusal reason", so T7 and T16 must name `reserve_usage_result` (see m4).
2. **`reserved_tokens_24h(owner_id, workspace_id=None)` ignores `workspace_id`.** Acceptable as a temporary B4 compatibility shim. Any caller that passes a workspace now gets the account total, which is the behaviour the spec wants.
3. **`_MEMBER_TOKEN_CEILING` not renamed.** Acceptable. The comment now gives the account-wide meaning.
4. **`members_at_ceiling` renamed to `accounts_at_ceiling`.** Verified that no committed code, web code or spec reads the old key. The uncommitted B4 `operator_summary` spreads `operator_counts`, and B4 must pick up the new key.
5. **ruff format finding left alone.** Verified that it predates B3R.

## Findings

### m1 (minor): the implementation notes misstate the access path for account totals

The notes say the `(owner_id, workspace_id, session_id)` index "serves the prefix scan". `EXPLAIN QUERY PLAN` shows something else: `SCAN u` over the whole of `study_review_usage`, then PK lookups on attempts and items. The items index is not used for the owner filter. `study_review_usage` has no `reserved_at` index, and its rows are deleted only by account erasure, not at retirement, so this scan grows with every reservation the deployment has ever made. It runs inside the `BEGIN IMMEDIATE` write transaction, which has the `_TRANSACTION_SECONDS` deadline. B2 had the same plan, and the cost is negligible at pilot scale.

Fix: correct the open-issue line in the notes. Record a follow-up: an index on `study_review_usage(reserved_at)`, or retention of usage rows, at the next schema step.

### m2 (minor): no test that a lease fenced by a stop returns `lost` at the ceiling

§8.2 defines `lost` as a "stale or fenced lease". The tests cover a stale lease (expired and replaced), a malformed or unknown lease and a wrong phase. They do not cover a revision moved to `stopping` by a learner stop while the account is at the ceiling. The code handles it correctly: `_active` requires `status == "working"`.

Fix: add a short test. Fill the ceiling, take a live lease in workspace B, request a stop, then assert `reserve_usage_result(...) == "lost"` and that the usage table is unchanged.

### m3 (minor): no deterministic race test across workspaces at the last stage

With an account-wide sum, two workspaces' attempts can now contend for the same final allowance. By reading the code I confirmed that correctness rests on `BEGIN IMMEDIATE`, which makes the sum-check-insert atomic. No test pins it.

Fix (optional): use two ledger instances on the same file, with one transaction held open, a barrier, or a hand-held `BEGIN IMMEDIATE` on a raw connection. Assert that only one of two reservations taking the account from `61,440 - 3,072` to the ceiling succeeds and that the other returns `budget_exhausted`.

### m4 (minor): the spec and the method name diverge until T7 and T16 update them

FIRST_SLICE T4 Do and the notes' "Superseded deviations" (B2 deviation 6) say that `reserve_usage` reports the reason. The reason actually comes from `reserve_usage_result`. The notes' open issues already say that T7 must call `reserve_usage_result`, and that T16 must state the account-wide ceiling, the refusal order and `accounts_at_ceiling`. Neither text names the method, though.

Fix: when T7/T16 land, name `reserve_usage_result` in `spec/backend/api-responsibilities.md`. Until then, the uncommitted B4 `_reserve` must not keep inferring `budget_exhausted` from `reserved_tokens_24h` after a `False`. Because the sum is now account-wide, that inference reports a lost lease as `budget_exhausted` whenever the account is near the ceiling. The notes already list this as required for B4/T7.

## Scope and hygiene

- Only the three listed files changed. No uncommitted B4 file was staged or modified by the commit.
- No secrets, `.env` or `data/` content. Layering is intact.
- The commit message carries the required trailers.
