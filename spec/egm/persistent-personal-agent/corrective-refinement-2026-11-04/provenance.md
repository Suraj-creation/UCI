# Corrective provenance and file-level evidence

Date: 2026-11-04. Newly authored comparison; not a historical review or runtime report.

## Authoritative sources and scope

The active packet is `spec/egm/persistent-personal-agent` in `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`, on `work` at `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. The initial index and tracked worktree were clean; four pre-existing untracked recovery files were recorded and protected. No branch switch or new branch is used. The separate checkout is observed on `teaching-environment`; earlier references to `openui` are historical, not a reason to switch it.

The original frozen review source remains available at `C:/Users/Govin/AppData/Local/Temp/uci-personal-agent-refinement-dbk1kx3c`. Its authoritative `review-input/input_manifest.json` is outside the repository. All nine entries were verified directly, as were the review criteria and supplied seven frozen hashes. An [exact-byte archive](frozen_review_inputs.zip) preserves the original manifest, criteria, nine candidate files and two original reviewer outputs (13 members); original files are unchanged. [The machine-readable provenance](provenance.json) maps members to their original paths, hashes and sizes. Copying these actual records is preservation, not reconstruction.

The lifecycle output reports five candidate reads: brief, execution/security, acceptance, workflow and U2, plus criteria and manifest (seven inputs). It did not review README, hypothesis, traceability or source study, even though they appear in the supplied manifest. The product reviewer reports all nine candidates plus criteria/manifest and auxiliary instructions. These are preserved reviewer read receipts, not a newly observed tool transcript. Matching bytes corroborate the input identities, not every historical read operation. The auxiliary product instructions are not part of the supplied lifecycle frozen-input set and are not represented as a newly frozen input.

The [lifecycle output](../reviews/refinement-2026-11-03/lifecycle_review.md) withholds unqualified alignment for its frozen LR-01/LR-02 ambiguities; the [product output](../reviews/refinement-2026-11-03/product_capability_review.md) has its own narrower-domain verdict. Neither verdict evaluates later fixes. [The earlier author dispositions](../refinement_review.md), [old evidence manifest](../evidence_manifest.json), [old validation](../validation.json) and owner receipts remain unchanged. Their claims are not fresh verification. All required lifecycle inputs are available. Original cloud six-lens raw GF reports remain unavailable and are not recreated; no separate attachment bytes are assumed equivalent to the frozen files.

## Frozen versus current repository bytes

“Before” means this task's inspected HEAD/worktree; “after” means the corrective candidate. A later owner approval of older bytes is not a review of the candidate.

| Document | Frozen SHA256 | Before SHA256 | After SHA256 | Lifecycle reviewer read? |
| --- | --- | --- | --- | --- |
| acceptance_plan.md | `72f26c85c86288a3e9e5903ded0c696dbb4ffa16288bb81e061588a3d983594f` | `de57dfe09b670a38cfde0271c715c3e44cc1c7ec02170cca165c69683e0fd1fe` | `1b8c57546db936aa864ff6164d8fbe07b35f49041e252e508e707b1020977b77` | Yes |
| concepts_brief.md | `5e7fa0408236229fca7e22f7dad5db7a11fa3e16d9e2fcd63fad487abc990efa` | `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db` | `629839bb0a124b20fda697a9a0d5f8ca9f17ec61ebf90725b8ca2331448dc59c` | Yes |
| execution_and_security.md | `4ccff1b8fe735c243adfacacf23e56fe515304d73d7cab7af9dde3239b7dffb5` | `6f17315df19ee43aeb8305ad3a20845857e5bd08e5e08b14859f16ae19b44d8a` | `315f9ee5726c42439ed94d229cfda92e7eb124cc70fc26f173e91aa45ce5bb78` | Yes |
| README.md | `2151879c9036c9b4f9dd9dffece6dd107a66d3212956a45ec2431b8fb9cabc39` | `9f5b0ffa8f157e87a57063e49e0c117be44ea4ce85374efe186f41e5f2171064` | `eff260c29014c4bf157050f0656902cfcd8717a1ffd8336344d987dd8456bea5` | No |
| requirements_traceability.md | `665b5b9ac7859dd6be61fe678a18fd41bc538778aa12a81087b77c3dbc8659f4` | `665b5b9ac7859dd6be61fe678a18fd41bc538778aa12a81087b77c3dbc8659f4` | `13216c778a1f93cb690401d49fa54f53378be14e2b22db16bb83ad986ebae6a8` | No |
| source_study.md | `60b24d75e0c2875f9fd7fe09b75f3d63d1ee79b3c50c6c75dee11402f0b4314d` | `60b24d75e0c2875f9fd7fe09b75f3d63d1ee79b3c50c6c75dee11402f0b4314d` | `60b24d75e0c2875f9fd7fe09b75f3d63d1ee79b3c50c6c75dee11402f0b4314d` | No |
| u2_workload_decision.md | `7a62422f3bd91b921e3e4363dfd83e46df46cc52f93c86264430277336f1870d` | `7a62422f3bd91b921e3e4363dfd83e46df46cc52f93c86264430277336f1870d` | `7a62422f3bd91b921e3e4363dfd83e46df46cc52f93c86264430277336f1870d` | Yes |
| workflow_state.md | `98a2c46f0f2dec0c2b833c2809a871936b8f0c8e6f8038b82207f2575bb22254` | `1dc4f275b80cf63294548180008edba383f90d155740428ac5af5bfea65acb08` | `7f4962a4158a126c028e9070412e635a3a58878d0101400f362066d73fd86e05` | Yes |
| working_hypothesis.md | `b7bd302a445f76428bccce8930fa4bccb421092f233db1dea80be32c07706d91` | `b7bd302a445f76428bccce8930fa4bccb421092f233db1dea80be32c07706d91` | `f946d1fe9adbbd2fbef6a913b99025108add808fd65aa49b5c9a430b8d2def47` | No |

| Other original input | Verified SHA256 |
| --- | --- |
| review_requirements.md | `3c01f1243e2d659df24e0647b66a3bc0590bc5f9439ae55261a454ab24ac7e09` |
| review-input/input_manifest.json | `b4d3609f45e710c867f9a82ca925238e373892c8e8caa461b6f4db9663ac6388` |
| review-output/lifecycle_review.md | `74a569724825686a02e0a73a49234045ffffef4dd945988de326cd6f0b9a9c69` |
| review-output/product_capability_review.md | `5d7a5cb6562816d99072019661c558e59bfaeed7c9f80e99985a0320179e937c` |

Five manifest documents had already changed since freezing: brief, execution/security, acceptance, workflow and README. Hypothesis, traceability, source study and U2 still matched the frozen bytes at this task's start. All seven current active documents changed by this pass are identified in [the file change report](file_changes.json); old/new hashes for non-frozen active records are included there. [Checksums](SHA256SUMS) cover every new artifact except the checksum file itself. U2 and source-study exact bytes, not merely normalized text, are verified in [preservation](preservation.json).

## Later decisions and historical boundaries

The prior aligned brief remains retrievable at commit `5f8616af0faa0cd411be270742f2790b50ab01e6`, SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`. Its approval does not apply automatically to the new hash. D01-B, D02-A, D03-B and D04 E-A remain governing through their unchanged decision receipts. D04 selects a formal-design direction, not qualification; E-B/E-C and the D03 retained arrangements keep their actual conditional dispositions. No later receipt resolves pause-preserving revision admission or selects a different running definition; the current explicit corrective instruction supplies those requirements.

The approved formal document and entire drafting evidence/decision subtree remain unchanged. Their old snapshot statements are not silently recast as approval of corrected contracts. In particular, Q1's earlier paused-revision phrasing will need reconciliation in a later explicitly authorized stage if the corrected concept is aligned. No D05 gate is advanced now.

## Installed workflow and stopping rule

Installed files inspected: `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-brainstorm/SKILL.md`, its `docs/codex.md` and `resources/execution_instructions.md`; local `AGENTS.md`, `AGENT.md` and `CODEX.md` govern the packet location and design-only scope. No installed package was modified or runtime-qualified.

Step 3, item 1 requires: “Notify the user in chat that `concepts_brief.md` has been updated (give its path).” The current request authorizes that corrective iteration and explicitly prohibits Step 4 advancement. The skill's normal parallel Goldfish workflow is not rerun because the owner expressly prohibits subagents and a recreated review. Author self-review is the only current assessment; it is not independence. No clarification loop, six-lens review, formal handoff or packaging/runtime test is represented as completed.

The next decision is explicit alignment on [the corrected concepts brief](../concepts_brief.md). [Finding dispositions](lr_dispositions.md) describe residual formal questions. No database, schema, gateway/lease protocol, provider, storage layout, worker placement, topology or continuous-availability arrangement is selected.
