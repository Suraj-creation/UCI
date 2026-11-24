# Owner direction: reviewed slice-by-slice implementation planning

Date: 2026-11-07 (Asia/Calcutta). Branch: `work`. Context HEAD: `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`.

## Exact owner direction

> I choose slice-by-slice. Prepare a file-complete implementation plan for the first responsibility lifecycle slice, preserving all approved decisions and remaining AVEN requirements. We'll review the plan before coding.

This explicitly changes the earlier full-spec-first delivery sequence to reviewed, bounded slices. It authorizes preparation of a scoped Step 5 implementation plan for Slice 1 now; it does not authorize production code, dependency/runtime installation, database operations, activation, deployment, staging or commits. The owner will review the concrete plan before coding.

The direction resolves the prior workflow question. Earlier full-spec-first statements remain preserved historical checkpoints; they are not used to ask the owner to repeat this choice. All approved architecture decisions and formal-section approvals remain governing. The complete AVEN scope, D01-D14/follow-ups, CAP/LOCAL-W/A-G/B-LR/GF obligations and later implementation/release evidence are retained, not declared complete or removed.

## Slice and review package

Slice 1 is authenticated responsibility lifecycle tracking end to end: durable admission/identity, immutable revisions, guarded pause/resume/cancel/reopening, original-command recovery, HTTP reads/commands and SSE continuity, visible status/history and interruption/scope/compatibility tests. No specialist execution, provider/computer action, automatic successful completion, proactive work, memory publication or production backup/retention activation is delivered by the slice. Accepted work has an explicit blocked planning intent and waiting-for-execution-support state; it does not pretend to run or complete the user's broader outcome.

[The file-complete plan](../implementation/slice_01_lifecycle_plan.md) is the single implementation list and describes proposed concrete Slice 1 bindings for owner review. [The machine-readable file inventory](../implementation/slice_01_file_inventory.json) accompanies it. A bounded Detailed Implementation section in [the formal draft](../../design_draft.md#detailed-implementation-plan-slice-1-responsibility-lifecycle) incorporates those exact artifact identities without duplicating the list. Approval of previous logical sections does not silently approve these new plan bindings.

The plan uses the existing EGM contracts and the writing-plans skill as a task-organization aid. The explicit design-only/no-code and review-before-coding instruction governs over generic skill examples that include implementation code, automatic commits or execution dispatch. Plan/source/provenance checking is authorized; application imports, exporters, tests, databases and environment installation are not run during this planning turn.

The previous complete approved draft is 175,817 bytes/SHA256 `f08a0721ae8e7e3b1c223dc4a778dd7d169caa635f584df6707b964f6aae80d2`. It remains an exact byte prefix of the plan-review candidate. Earlier approvals/research/validations and the 81-row readiness baseline are preserved. [Current plan verification](../implementation/slice_01_plan_validation_2026-11-07.json) records file/path coverage, source evidence, plan/prefix identities and qualification limits. Its documentation checks are not runtime acceptance or independent Goldfish closure.
