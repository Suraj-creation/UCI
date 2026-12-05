# Recovery attempt 2: historical EGM source recovered; UCI packet still missing

Date: 2026-11-03 (Asia/Calcutta). This records the owner's request to continue recovery after the [local continuation plan](local_continuation_2026-11-03.md). The earlier plan and [verification record](local_continuation_2026-11-03_validation.json) remain unchanged. [Fresh checks and provenance](recovery_attempt_2_2026-11-03_validation.json).

## Source recovered

The historically reported EGM commit, `a119668d7dc5d558664ba711d4671d11fb7270a8`, resolves in the [upstream EGM repository](https://github.com/google/elephant-goldfish-model/commit/a119668d7dc5d558664ba711d4671d11fb7270a8). A separate scratch Git repository was fetched directly at that commit and checked out without altering the installed plugin or either UCI checkout.

- Recovered tree: `fef3d7c1677efc0bec6520d9b0d625b0c9f6215b`.
- Scratch checkout: `C:/Users/Govin/AppData/Local/Temp/uci-recovery-pass2-ivdsxnb4/egm-a119668d`.
- Source archive: `C:/Users/Govin/AppData/Local/Temp/uci-recovery-pass2-ivdsxnb4/egm-a119668d-source.tar`.
- Archive SHA-256: `fb38ad68fa8df65849f99903e3e843410153a230e9a516391af783a0b321bfaf`.
- `git fsck --strict --no-reflogs` passed. The archive's commit header matches the full commit. All 229 archived file/link entries match their Git blob identities; all 76 files under `agents/`, `resources/`, `skills/` and `docs/` are present.

The brainstorm skill, Codex integration and execution instructions have the same text as the installed bundle after CRLF normalization. The historical harness guide differs and was read separately. Exact hashes and comparison scope are in the fresh record. This recovered upstream source identifies the workflow at the recorded pin; it does not prove the bytes of the original cloud installation, its packaging or its execution receipts. No plugin was installed or replaced and no native EGM invocation or new review occurred.

## Additional UCI recovery sources checked

| Source | New evidence | Limit |
| --- | --- | --- |
| T3 thread title/checkpoint search | No thread titled `Set up UCI`; the checkpoint search returns this current continuation only | This is the local server's search, not an exhaustive search of the original cloud account |
| Original environment-link capability | Invocation is unavailable in this session | The original cloud filesystem cannot be inspected through this tool; its contents are unknown |
| Retained UCI pull-request refs | Only PR refs 1 and 2; their tips are the already-known branding and explorable-lessons commits | Neither supplies a new candidate history for the missing packet |
| Connected repository search | One matching repository, `Suraj-creation/UCI`; repository metadata reports zero forks | No alternate connected UCI repository was identified; the archived-repository filter was not applied by the connector |
| GitHub Actions artifact inventory | Existing `gh` CLI returned zero repository artifacts | The connector lacked the repository-wide listing operation, so the read-only CLI supplied this check; no workflow was run |
| Global commit-prefix searches | Returned 2, 2, 5 and 3 candidates for the four prefixes, respectively | All returned candidates are unrelated repositories with commits predating this investigation. Searches are capped and not exhaustive. A short hash match is not recovery provenance |
| Local exports and nearby copies | No matching filenames or selected text markers in the checked Documents/ChatGPT and Documents/Codex exports; no feature filenames in Downloads or pocket_uci; no additional related Git clone in the checked roots | This is a bounded local search, not an assertion about every disk or backup |
| Selected local ZIP member inventories | No original feature-packet filenames in the three relevant product/research archives checked | Archives were inspected without extraction or execution; this does not cover unprovided archives elsewhere |
| Local Codex sessions/index | No session filename for the original cloud conversation; only this current T3 session contains the checkpoint markers | The current session includes the supplied handoff and cannot serve as an original archive |

The fresh record preserves sanitized candidate identities and search boundaries. Unrelated search-result prose was not used as evidence. None of these checks recovers `192df887`, `d45c57e3`, `eef82138` or `136bd41c` as UCI history, and none proves that the original material is permanently deleted.

## Remaining prerequisite and continuation

The missing source is still the original `durable-agent` snapshot at `136bd41c`, or a verified descendant/archive carrying `spec/egm/persistent-personal-agent/` and its full evidence packet. It must include the brief, hypothesis, U2 decision and validation, original workflow/discovery and traceability records, directives, acceptance/evidence/security plans, frozen review input, six raw Goldfish reports and preservation/source manifests. The exact W01-W20 and A-G assertions remain unavailable. Their abbreviated descriptions in the [handoff](../handoff/HANDOFF.md) are not substitutes for those originals.

A source-location question has been sent to the owner while recovery checks continue. An accessible original cloud workspace, verified export/archive or repository ref containing that history would permit the next recovery step. No assumption is made that lack of a response supplies a source or authorizes reconstruction.

Once a source is available, verify its full commit lineage and bytes before bringing documents forward; preserve both histories. Read the original packet and continue the already-authorized EGM brainstorm Step 3 refinement. Keep the accepted U2 workload, GF obligations, reviewer dissent, architecture alternatives and A-G requirements. Do not repeat workload alignment. The next approval after refinement remains alignment on the concrete revised brief, followed separately by the EGM handoff choice.

Until the packet is recovered, the original brief and workflow cannot be edited as requested without inventing their contents. This prerequisite comes from the owner's [continuation instructions](../handoff/CONTINUE_PROMPT.md). No concept is finalized, acceptance scenario passed, finding closed or architecture chosen by this recovery attempt.

## Boundaries

Work remains in `DeepTutor-work` on branch `work`; the original `DeepTutor` checkout stays on `openui`. Only this new recovery note and its verification JSON are added in this attempt. Earlier local records, the historical handoff and application source remain unchanged. Scratch code and the recovered upstream EGM source/archive are outside both checkouts. No application dependency installation, workload execution, provider write, external message, new Goldfish review, formal drafting, implementation, commit, push, PR, merge or deployment occurred.

The original checkout's HEAD, branch, tracked diff and index entries match the prior checkpoint. Its status inventory gained an untracked `verification-results.json` under the separate generative-UI architecture walkthrough while this recovery ran. No recovery command wrote that file; it was not read or altered. This observed status difference is retained in the fresh verification record instead of claiming the entire original checkout's file inventory stayed identical.
