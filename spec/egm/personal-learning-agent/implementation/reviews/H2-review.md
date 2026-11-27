# H2 review — paired-backup restore ownership, OD-5 disposition, complete link verification

Reviewer: independent goldfish reviewer (fresh context). Date: 2026-11-27.
Range: `d764af7..a0d5ff5` (one commit, `a0d5ff5`). Binding inputs: `S1_HARDENING_PROMPT_2026-11-27.md` (OD-5 item 1; "One settlement path and complete restore evidence" paragraphs 2-3), FIRST_SLICE §5.3, §6.7, AC-72 to AC-74, the H0 and H2 sections of `S1_IMPLEMENTATION_NOTES.md`.

## Verdict

**changes-required** (2 major, 3 minor). No blockers. The ownership, coldness, digest, intent-marker and operator-record v2 work matches the brief and AC-72/AC-73, and it is well tested. The tests are deterministic: the lock test syncs on a `ready` line, and the kill hook is a no-op seam. Two edge behaviours undermine evidence the brief asks for:

- a well-formed but foreign `verify` cursor can produce `clean: true` without checking anything;
- the implementer's extension of "shared" to a Practice backup listed in another cut leaves that other cut restorable with a file that the first cut classifies as the erased owner's backup.

## Commands and results

| Command | Result |
| --- | --- |
| `pytest tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_native_check.py` (fresh home) | 275 passed |
| `pytest tests/responsibility/ tests/cli/` (fresh home, one run) | 1763 passed, 17 skipped, 2 failed: `test_a_withdrawn_source_closes_the_claim_blocked_and_is_never_claimed_again[withdrawn,digest_changed]` |
| Same two tests at base `d764af7` in a temporary worktree, with `tests/cli/test_study_review_cmd.py` collected (`-k withdrawn_source_closes`) | Same 2 failures. Inherited H1 order dependence, as the H2 notes report. Not caused by H2. |
| `pytest tests/logging tests/api/test_continue.py` | 39 passed |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` |
| `lint-imports` | `Contracts: 5 kept, 0 broken.` |
| `python scripts/export_frontend_contracts.py --check`; `npm run contracts:check` | exit 0 / exit 0 |
| Probe (temporary test file, deleted, not committed): route `verify` with a hand-built well-formed cursor | `200`, `clean: true`, `complete: true`, `checked: 0` on a ledger whose honest run reports `findings: 1`, `clean: false` |
| Probe: cursor with key `["x", 1, "y"]` | `ValueError("Invalid cursor")` escapes `verify_outcome_links`; the route does not catch it, so the server returns 500 |
| Probe: the deviation-3 cross-cut fixture (`test_a_practice_backup_listed_in_another_cut_also_retires_the_cut`), then `fence-restore` of the other cut | Exit 0 before deletion, with the shared file present and still listed. Exit 0 after deletion with a version-2 confirmation. |
| Probe: a `deleted` Practice file of an erased owner put back on disk | Refused `practice_backup_of_erased_owner` (correct) |

No web source changed (only generated contracts), so `check:fast` was not required. No `.env`, `data/` or secret was read.

## Conformance summary

- **Ownership from paired Practice files (brief ¶ restore, AC-72 a/b).** Met. `_practice_owners` adds `role: "practice"` owners. Identity absence and the operator record apply to them. `live_absent` stays computed from the study-review owners only. A current Practice-only owner passes with the live store present or removed. An erased one is refused before `_mark_pending`, and the snapshot (cut, Practice files, inventory) stays byte-identical.
- **Operator finishes after delete / retire (AC-72 c).** Met. Both routes are tested: classification by `purge-copy` then delete, and direct delete. Each needs a version-2 confirmation bound to `cut_at` plus the current listed SHA-256. A retired cut (`delete_marked_at`) stays refused.
- **OD-5 classification (AC-72 d/e).** Met for in-cut sharing and for an unreadable or unsafe copy. Unrelated clean cuts keep their entry and bytes. Cross-cut sharing: see M2.
- **Digests and coldness (AC-73 a/b).** Met. Every retained non-sidecar file is checked for coldness (hot journal, non-empty `-wal`, fcntl probe of the SQLite lock bytes) before any digest comparison, and before the marker or the copy changes. The lock test uses a real second process (reader and writer). Sidecar bytes are not compared (deviation 2, justified).
- **Interrupted update (AC-73 c).** Met. The marker is written atomically before the copy commit and removed by the final rewrite. `_identify` gates on action and on `owner_ids ⊆ named`. A re-run re-inspects the copy (`remaining & erased` gives `copy_unsafe` or retire). A digest drift without a marker is never repaired.
- **Wrong home / identity / record (AC-73 e).** Met (`generation_unknown`, `identity_wrong_home`, `identity_unverified`, `erasure_set_unavailable`, `operator_record_invalid`). The 30/35-day retention, stopped-copy checks and v1/v2/v3 paths are unchanged, and AC-66/AC-49 still pass.
- **Complete verification (AC-74 a/b/c).** Met for honest use. Paging uses the keyset `(created_at, id, revision)`, which is the PK plus `created_at`, so it is a total order. The 1206-link cut is fully covered, and an older pending link resolved late is reached on page 1. `clean` needs `complete`, `checked > 0`, `unreadable == 0` and zero findings. A missing Practice DB opens `mode=ro` and fails, so it counts as `unreadable`, not clean. AC-74 (d) on the approved host remains H6/T23, as the notes state.
- **Operational scans labelled.** `next_native_review.coverage` is in the summary. The revocation oracle's coverage is only an in-memory attribute: see m2.
- **Privacy.** CLI output adds counts and the strings `Cut: kept/retired` only. No new log fields, so `EVENT_FIELDS` is unchanged (consistent with §9.1). The verify response returns identifiers only.
- **Layering and scope.** Clean. Only the files the batch needs changed, plus spec, contract and notes.

## Findings

### M1 (major) — a well-formed foreign cursor yields a `clean` verdict without any check

`deeptutor/app/study_review.py` `_decode_verify_cursor` / `verify_outcome_links`. The cursor is unsigned and carries `retained`, `covered`, `checked`, `unreadable` and `findings`. The service trusts these values, so `complete` and `clean` are computed from whatever the caller supplied.

The probe sent `{"key":[1e18,"",0],"retained":0,"covered":0,"checked":1,"unreadable":0,"findings":0}`. The route returned 200 with `clean: true` and `complete: true` while reading zero links, on a ledger whose honest run reports a finding.

The likely accident is not malice. An operator can splice a `next` taken from another run, host or copy into a run against a different store. This is plausible during X4/T23 rehearsals "on appropriate copies". The spliced run then reports `retained` and totals from the other store. The notes' deviation 5 says "a forged one is a 422", but that is only true for malformed cursors. The brief makes the `clean` verdict canary and restore evidence, so it must not be producible this way.

**Fix.** Authenticate the cursor: HMAC it with a per-home secret, for example the key behind `owner_hash`. Bind it to a run id or start time and to the ledger identity. Alternatively, keep the run totals server-side under a run id. Add a test showing that a well-formed cursor the service did not issue gets 422, and correct deviation 5.

### M2 (major) — a Practice backup "shared" across cuts is marked for deletion, yet the other cut stays restorable with it

`deeptutor_cli/study_review_cmd.py` `_shared_practice_backup` (cross-cut branch) and `_check_recovery_set`.

Deviation 3 says a Practice backup listed in another cut counts as shared "(deleting it would break the other cut)". But `_unsafe` then marks **every** file of the retiring cut `delete`, including the shared file. The runbook deletes it, which breaks the other cut anyway. Before that deletion, `fence-restore` of the other cut checks only that cut's own `owner_id` labels. The probe on the PR's own fixture showed it exits 0 with the shared file present, although the retired cut lists that same file as the erased owner's Practice backup. That is a path to restoring erased Practice data, and the brief lists "resurrection after restore" as a hard stop. After deletion, the other cut restores with only a confirmation and with a current owner's Practice backup missing. The brief says "if the coordinated recovery cut cannot be proved clean and usable after removal, retire the affected cut".

**Fix (any one, with a test):**

- In `_check_recovery_set`, treat a retained Practice path as erased when any inventory entry lists that real path for an owner in the erasure set (`practice_backup_of_erased_owner`).
- On cross-cut sharing, retire every cut that lists the file, since none can be proved clean after removal.
- Refuse the classification (`delete_required` without marking the shared file) and require the operator to decide.

Then align deviation 3 and the api-responsibilities text.

### m1 (minor) — a cursor with wrong key types escapes as a 500

`_decode_verify_cursor` checks that `key` is a list of three items but not their types. `outcome_links_page` then raises a plain `ValueError("Invalid cursor")`, which the route does not map. The probe confirmed that `ValueError` escapes; the route turns it into a 500.

**Fix.** Validate `key` as `[int|float (not bool), str, int (not bool)]` in the decoder, so the error is `InvalidVerifyCursor` (422). Add the case to `test_verify_refuses_a_cursor_it_did_not_issue`.

### m2 (minor) — the revocation oracle's bound skips the newest links, and its coverage is invisible

`revocation_check` restarts from the oldest in-scope link on every sweep and stops after `_REVOCATION_PAGES × _REVOCATION_SCAN` (10,000) links. Above that, the newest writes are never examined. These are the most likely post-revocation writes, and the old newest-1000 scan always reached them. `scan_coverage["revocation_check"]` is an in-memory attribute that is neither in the operator summary nor logged, so the "labelled" coverage is not observable. Pilot scale makes this unreachable today.

**Fix.** Do one of the following, and surface `scan_coverage` in the operator summary or a counts-only log:

- carry the page cursor across sweeps (round-robin);
- or scan newest-first when the bound is hit.

### m3 (minor) — "matching digests" is printed for a copy whose digest was accepted, not matched

On a `fence-restore` re-run with a `pending` fence marker, `_identify` accepts the copy's SHA-256 without comparing it. `_check_recovery_set` still counts the copy in `verified`, and the CLI prints "n retained file(s) cold with matching digests".

**Fix.** Count only files actually compared, or print the re-established copy separately ("copy re-established from intent marker").

## Not findings (checked)

- The `_OperatorRecord` dict subclass is falsy when it erases nobody. All "record supplied" tests use `is None`, so this is correct.
- POSIX lock-probe semantics: the probe's `close()` would release this process's own fcntl locks, but no connection to a recovery-set file is open at that point.
- The confirmation is bound to the SHA-256 listed now, so a confirmation made before a purge cannot satisfy a cut changed after it.
- A `deleted` file put back on disk is still caught by the erasure-set check.
- The inherited H1 order dependence is reproduced at the base. It stays tracked for T17.

## Verification

Candidate `a01e3fad83b4d760eccdfb2e6b28f9a2ca217c34`. Fresh Codex reviewer `/root/h2_verify` (GPT-6.2 Sol extra high), with no implementation history. **Approved for the qualified fixed-cut scope.**

- M1 and m1: authentication covers the entire cursor, scopes it to the issuing service and store file, and validates its types. The foreign-issuer and foreign-store regressions passed, along with the route's malformed cursor and authentic pagination tests. Compared counts must match at both ends of the run. The fixed-cut requirement is explicit in §6.7.
- M2: retiring the affected cut also retires dependent cuts in the same inventory write. The recheck exercises a dependent cut before and after file deletion, and verifies an unrelated cut stays eligible.
- m2 and m3: the operational scan rotates and publishes its coverage. A resumed copy is identified separately from the matched digests.
- Both inherited H1 log assertions passed with the CLI tests collected.

On Windows with an isolated temporary home, `pytest tests/responsibility/test_study_review_native_check.py tests/cli/test_study_review_cmd.py tests/responsibility/test_study_review_execution.py -k 'another_service or labels_its_coverage or listed_in_another_cut or interrupted_fence_leaves or withdrawn_source_closes or verify_pages' -q -p no:cacheprovider` returned 7 passed. A second focused run of route verification, Practice-only owners, shared backups, coldness, interrupted purge and digest refusal returned 16 passed. Architecture boundaries and whitespace check passed. POSIX lock and real process-kill qualification remain Linux checks.
