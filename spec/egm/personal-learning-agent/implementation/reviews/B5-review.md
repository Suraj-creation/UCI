# B5 review: study-review router and Continue targets (T8, T9)

Reviewer: independent fresh-context reviewer ("goldfish").
Range: `a77a6325471189d90495fff44755500e5b88c2a1..69d245f801e750dad573137851c20f0f98fcb4d1` on branch `claude/affectionate-maxwell-27vh8y`.
Date: 2026-11-26.

## Verdict

**Changes required.** I found one blocker, two major findings and six minor findings.

Most of the router is sound and its tests are strong. A practice-bound `check` or `rate` takes `submit_check` or `rate` (tx1) and then the port, and the port commits tx2 under the key. The reply is always projected from the ledger, so it shows the link's committed state. Replays write nothing and do not read Practice. A process without the store lock answers 503 before tx1. Archived workspaces and observed revocations get the generic 404 on every protected route and in Continue. The AC-64 route tests are deterministic (thread events and no sleeps) and cover both orderings and all three in-process cuts.

The blocker is new in this batch. The router now awaits Practice reads between the `service.actor` check and tx1. A loop poll that observes a revocation during those awaits does not stop tx1, so a learner-originated ledger write commits after `observed_at`. §6.9 and AC-8/AC-67(c) forbid this.

## Method

1. **Reading.** I read the following documents:
   - the continuation brief, which is binding (OD-5, OD-17, OD-2, the T6–T8 interleaving case, the authority recheck and the archived-workspace rules);
   - FIRST_SLICE.md §6.1–§6.9, §7, §8.1–§8.4, §9.1, §9.3, §9.5, §5.7 and §10.3 (AC-1–5, 8, 9, 14, 17, 23, 25, 26, 31–33, 35, 36, 42, 48 as amended, 49, 50, 51, 63, 64, 67), plus §13 T8 and T9;
   - OWNER_DECISIONS_2026-11-26.md;
   - the B4 and B5 sections of S1_IMPLEMENTATION_NOTES.md.
2. **Code.** I read the full diff and the code it relies on: `StudyReviewService.actor`, `_member_state`, `availability_reason`, `projection_source`; `PracticeCheckPort.record`, `resolve_sync`, `_under_key`, `_write_in_scope`, `bind_reason`, `check_item`; and the ledger's `guided_action`, `submit_check`, `rate`, `_repeat`, `held_back`, `receipt`, `command`, `retire_expired`, `_settle_link`.
3. **Probes.** I ran two throwaway tests from the scratchpad. They are not committed and the product tree was not modified. Each imported the `route_env` fixture:
   - **P1.** In the middle of a request, a wrapped `port.check_item` removes the member and runs `service.poll_once()`, so `study_review.revocation_observed` is logged before tx1. Result: the `guided:check` receipt and the pending link were committed at the observation time, and the port then refused the link with `access_lost`. No Practice event was written.
   - **P2.** A practice check was submitted with option `C`, and the clock was moved past review expiry plus 181 days so that `retire_expired` deleted the guidance and the link. Brute-forcing `_fingerprint(["guided","check",id,revision,v,a,c,None,None,None,None])` over `a in A–E`, `v < 40` and `c in {None,1–4}` against the surviving receipt row recovered `('C', 2, None)`.
4. **Commands.** Each command ran with a fresh `DEEPTUTOR_HOME` and a timeout:

| Command | Result |
| --- | --- |
| T8: `pytest tests/responsibility/test_study_review_native_check.py tests/responsibility/test_study_review_guidance.py` | 174 passed |
| `pytest tests/responsibility/test_study_review_native_check.py -k route` | 66 passed |
| T9: `pytest tests/api/test_continue.py` | 9 passed |
| `pytest tests/api/test_continue.py tests/responsibility/test_study_review_notices.py tests/responsibility/test_study_review_execution.py tests/responsibility/test_study_review_live.py tests/responsibility/test_study_review_ledger.py tests/responsibility/test_handoff_access.py tests/api/test_learning_offers.py` | 237 passed, 1 skipped (opt-in live) |
| `pytest tests/responsibility/test_handoff_listener.py tests/responsibility/test_study_review_checks.py tests/api/test_practice.py` | 115 passed |
| `pytest tests/api/test_frontend_contract_export.py tests/responsibility/test_handoff_compat.py tests/responsibility/test_integration.py` | **1 failed**, 22 passed: `test_handoff_compat.py::test_openapi_existing_responsibility_paths_and_components_unchanged` (M2). It also fails at the base `a77a632` (checked in a temporary worktree, since removed). |
| `python scripts/check_architecture.py` | Architecture boundaries: OK |
| `lint-imports` | Contracts: 5 kept, 0 broken |
| `ruff check` on the touched Python files | All checks passed |
| `cd web && npm run contracts:check` | Passes, but it only compares the generated TS with the committed (stale) `openapi.json` |

No `.env`, `data/` or key files are in the diff.

## Findings

### B1 (blocker): tx1 commits after an observed revocation

**Where.** `deeptutor/api/routers/study_reviews.py`, in `_apply` (about lines 1025–1056) and `_guide` (about 1119–1129).

**Problem.** `_guide` enters `service.actor(proof, write=True)` and then awaits Practice:
- `_prospective_binding` → `port.bind_reason` when the row is new;
- in `_apply`, `port.check_item` and `port.native_since`.

Only after those awaits does it call the synchronous `ledger.submit_check`, `ledger.rate` or `ledger.guided_action`. Each await yields the event loop, so the loop poll can run between the actor check and tx1. If that poll observes a revocation (`study_review.revocation_observed`), tx1 still commits after it: the receipt, the learner's answer in the pending link, guidance `submitted` and the notice acknowledgement.

The port's in-thread recheck then refuses the Practice write. Evidence integrity therefore holds, but §6.9 ("no learner-originated ledger write … is *initiated* after that observation") is broken. AC-8 and AC-67(c) assert the same guarantee. The window comes from this batch. Before B5, the private path ran `guided_action` with no await after the actor check.

**Evidence.** Probe P1 (Method step 3). Receipt `guided:check` and the link were both created at the observation time, and the link was then refused with `access_lost`. The existing AC-67 test (`test_route_a_write_admitted_before_the_revocation_finishes_but_the_reply_is_a_404`) only applies the revocation after tx1, at `before_practice_commit`. It never covers a poll that runs during the pre-tx1 Practice reads.

**Fix.**
1. Re-validate authority synchronously, with no `await` before the ledger call, immediately before each learner-originated ledger write. For example, wrap the `submit_check`, `rate` and `guided_action` calls in `with service.actor(proof, write=True):`. Its profile and `current_account` checks start after any earlier observation, so a removed or denied member raises `PilotUnavailable` or `AccessError` (404).
2. Add a deterministic route test that runs `poll_once()` with a revocation cause from inside `check_item` (and from `bind_reason` for a first command). It should assert:
   - no receipt, link or guidance change;
   - a 404 reply;
   - no Practice event.

### M1 (major): retained receipts reveal the learner's answer after the retention window

**Where.** Mainly the ledger (`retire_expired`, receipts) and deviation 2 in the B5 notes. This predates B5: guided receipts were added in B3. B5 now relies on it (new `ledger.receipt()`, the `review_unavailable` lookup).

**Problem.** `retire_expired` never deletes or scrubs `study_review_receipts`. A `guided:check` receipt stores `fingerprint = sha256(_encode(["guided","check",review_id,revision,version,answer,confidence,…]))`. The fingerprint is unkeyed, and `review_id` and `revision` sit in the same row. A choice or short answer can therefore be recovered by enumeration for as long as the receipt exists, which is until account erasure: after the guidance is deleted at expiry (§5.7), and after the scrubbed link is deleted at `retain_until`.

§9.5 says receipts are "removed only with the review at retirement". §5.7 and OD-5 bound learner answers to review expiry, and outcome links are answer-free. Deviation 2 records "receipts survive retirement" as a code fact and keeps it. It does not note that the fingerprint makes the answer recoverable.

**Evidence.** Probe P2 recovered `C` from the receipt after the guidance and the link had both been deleted.

**Fix.**
1. Keep the row so that `review_unavailable` can still be told apart from `receipt_missing`.
2. At retirement, in the same `secure_delete` transaction, replace the fingerprint of every receipt of the retired review with a value that does not depend on the answer (for example `sha256(command_id)` or a constant). Alternatively, compute guided fingerprints with an HMAC under a per-store key.
3. Add a ledger test that asserts the answer cannot be derived after `retire_expired`.
4. Reconcile §6.1.3 and §9.5 (and T16) with whatever is chosen, and raise it with the owner if the retention statement changes.

### M2 (major): a committed test fails (OpenAPI snapshot drift), and the notes say contracts pass

**Where.** `web/contracts/schema/openapi.json` (snapshot) and `tests/responsibility/test_handoff_compat.py::test_openapi_existing_responsibility_paths_and_components_unchanged`.

**Problem.** The test renders the live OpenAPI and compares it with the committed snapshot. It already failed at `a77a632`, because B3 extended `GuidanceAction`. B5 adds much more drift: the guided command and view, notices, operator routes, `held_back`, Continue fields and the availability reason. No batch has recorded the failure. The B5 notes say "contracts:check currently passes", but `contracts:check` only regenerates the TS from the stale snapshot, so it cannot detect this. A failing test in the repository breaks the "task is done only when its tests pass" rule and will block T17.

**Fix.** Regenerate `openapi.json` and `web/contracts/generated/api.ts` now (`npm run contracts:generate`), review the schema diff, and make the test pass. If that is deliberately left to T12, record the failing test by name as a known red test in the notes, with T12 as its owner.

### m1 (minor): a passing write is answered with the generic 404 when Practice cannot be read

**Where.** `study_reviews.py`:
- in `_guide`, the final `reviewed = await _guide_projection(...)`, which is not wrapped by `_guide_source`;
- `_check_receipt`, which calls `service.projection_source(record)` unguarded.

**Problem.** `StudySourceUnavailable("unavailable")` is a transient Practice or source read failure. Here it maps through `_actor` to 404 "This review is unavailable." In two cases that reply is not truthful:
- a check whose tx2 just committed, if Practice becomes unreadable when the reply is built;
- a receipt lookup during an outage. The body then carries neither `receipt_missing` nor `review_unavailable`, so a T13 client cannot choose between "Check saved" and resubmitting.

AC-67(e) allows the generic 404 only when the review is in fact unavailable.

**Fix.** Map an unavailable (not withdrawn) source to the generic 503 in both places, as `_guide_source` already does for `submitted` and `checked`. Add one test for each.

### m2 (minor): a check question shown before guidance can become the private check

**Where.** `detail` and `download` with `_held_back` and `_prospective_binding`; the binding decision in `_guide`.

**Problem.** Suppose the detail is read while the prospective binding is `practice`: `native_check` is on and Practice is readable. Nothing is held back, so the learner sees the last generated question. If the first guided command then binds `private` (`native_check` turned off by the operator, which is the documented rollback lever, or Practice unreadable, AC-42), that same question becomes the held-back private check, and its self-assessment is stored as a delayed check. No native evidence is affected, but the held-back measurement is contaminated and nothing records the exposure.

**Fix.** Do one of the following, and note the choice for T16:
- treat any review that has no guidance row as possibly private, and hold back for the detail too;
- record the exposure, for example by not counting the self-assessment as held back.

### m3 (minor): `/availability` can raise a 500

**Where.** `availability()` calls `service.availability_reason()` outside `_actor`.

**Problem.** `owner.study_review_ledger()` raises `OwnerError("owner_closed")` during shutdown. `availability_reason` catches only `ProfileError`, `StudyReviewConflict` and `StudyReviewUnavailable`, so `/availability` returns a 500 for every authenticated caller in that window.

**Fix.** Catch `OwnerError` in `availability_reason` and map it to `store_busy`, or catch it in the router.

### m4 (minor): deviations that need spec and contract reconciliation

These are tracked, but some change acceptance text:
1. **Auth disabled.** Availability returns 200 `{enabled:false}` (`auth_disabled` for an admin). AC-33 and §8.8 say 404.
2. **`command_id`.** It is required only for a practice `check` and for `rate` (§6.1.1 lists check, rate, self_assess and remind). So until T13 sends it, the AC-38 and AC-63 receipt lookup cannot work for a private check.
3. **Non-members.** On a home with a topology or store problem, a non-member receives `unavailable` rather than `not_member`.

All three are conservative. They must be recorded in T16, and AC-33 should be amended or the 404 implemented.

### m5 (minor): AC-67(d) does not test the native Practice side through a route

**Where.** `test_route_after_a_revocation_is_observed_every_protected_read_is_a_404`.

**Problem.** The assertion "native Practice keeps its ordinary archive behaviour" reads `PracticeStore.state()` directly. It does not call the Practice HTTP route under an archived workspace, so it does not show that the route still behaves as before.

**Fix.** Call the Practice question route, or state explicitly that the archived Practice route is out of scope for S1.

### m6 (minor): small consistency issues

- **Prose `confidence` is dropped.** A practice prose `check` accepts `confidence` and puts it in the receipt fingerprint, but never stores it: `rate` creates the link with `confidence=None`. Either reject it (409) for a prose item or carry it to the link.
- **Unused `live` field.** `ledger.receipt()` returns a `live` field that the router never reads. Remove it, or use it instead of the second `command()` query.
- **Mismatched bind log.** If two first commands race, `study_review.guidance_bound` can log the stored `binding` with the other request's `reason`.

## Brief and acceptance conformance

**Met by this batch (route and Continue parts):**
- **AC-1, AC-2, AC-4, AC-5, AC-14, AC-17, AC-23, AC-25, AC-26, AC-31, AC-32, AC-35, AC-36, AC-42, AC-51 (route), AC-63:** each has a test that asserts the case.
- **AC-48 (API):** the API returns codes only, and no route text says the provider stopped or billed.
- **AC-49 (route):** the generic 404 is returned.
- **AC-64 (route):**
  - a replay or a stale client during the paused writer sees `pending`, and a replay writes nothing;
  - the refusal-first ordering ends `refused` with no event;
  - the cuts at `after_tx1`, `after_practice` and `after_tx2` recover the original key, an identical frozen payload, one event and one schedule change.
- **B2 F4:** `ValueError` maps to 422, and `StudyReviewUnavailable` or an incompatible store maps to 503.

**Partly met:**
- **AC-67:**
  - Met: (a), (d), (e) and (f), on the route and in Continue.
  - Not met: (c), "no learner-originated ledger write after `observed_at`", fails in the pre-tx1 window (B1).
- **AC-33:** the 404 versus 200 difference is a deviation (m4).

**Out of this batch's scope:** OD-5 purge (T18) and OD-17 (B3R) are untouched. The deviations are conservative except where noted (deviation 2: M1; deviation 7 is acceptable under AC-67(e)). The B4 open items N1 and m4 are still open, as the notes say.

## Verification

Fix range `87257ef..30a6d7c` ("fix(s1): B5 review round 1"). I re-read the changed code in `study_reviews.py` and `study_review_ledger.py`, the new and changed tests, the FIRST_SLICE.md edits (§6.1.3, §8.8, §9.5, AC-33) and the notes under "B5 review round 1". No product code was changed during verification. Scratch probes were removed and not committed.

| ID | Severity | Status | Evidence |
|---|---|---|---|
| B1 | blocker | **Resolved** | Every learner-originated ledger write in `_apply` (`guided_action` on the private, prose and replay paths, `submit_check`, `rate` and the replay `rate`) now runs inside `_write(service, proof)` = `service.actor(proof, write=True)`, entered after the last Practice await (`bind_reason`, `check_item`, `native_since`), with no await up to the end of tx1. The loop's observation (`_observe_members` after `_recheck` returns from its thread) runs on the event loop, so it cannot interleave between the re-check and the synchronous write. A poll that removed the member is refused by `profile.member`, and an access denial is refused by `access.current`. `ledger.guided` is read-only (`_transaction(write=False)`), so the fixer's statement about it is correct. Both new route tests (`..._poll_during_the_practice_read_before_tx1_...` and `..._poll_during_the_bind_read_of_a_first_command_...`) fail at `87257ef` (run in a scratch worktree with the new test file) and pass at `30a6d7c`. They assert the `revocation_observed` log, a 404, no link, no Practice event, and unchanged receipts and guidance. |
| M1 | major | **Resolved** (one gap, N1) | `retire_expired` sets every receipt fingerprint of a retired item to `retired`, in the same transaction with `secure_delete=ON`. The filter is on `retired_at IS NOT NULL`, so stores retired by older code are scrubbed on the next sweep. The rows (command id, review id, revision, action, time) stay, so `receipt()` still answers `review_unavailable`. `test_retirement_scrubs_every_receipt_...` shows the answer can be guessed before retirement and cannot be derived after it. §6.1.3 and §9.5 now describe the retained row truthfully. No retention period changed, so this does not need an owner decision, although the notes still raise it with the owner. |
| M2 | major | **Resolved** | `openapi.json` and `generated/api.ts` were regenerated. `python scripts/export_frontend_contracts.py --check` exits 0, `npm run contracts:check` passes, and `test_frontend_contract_export.py`, `test_handoff_compat.py` and `test_integration.py` pass. The notes now name the three unrelated red `npm run test:node` tests (`architecture-contracts`, `chat-idle-recovery`, `german-locale-quality`) as known red tests for T12/T14 that must be green before T17. |

Minors: m1, m3 and m6 are fixed with tests. m4 is reconciled in FIRST_SLICE.md (AC-33 and §8.8) and in the notes. m5 is resolved by stating the scope. m2 is recorded for T16 and the owner, with a correct analysis, which I accept.

New observations from the fix (none blocks the batch):

- **N1 (minor), a reused command id is silently accepted after retirement.** `_repeat` now treats a `retired` fingerprint as a repeat whatever the request targets. Before the fix, reusing a command id from another review raised `StudyReviewConflict` ("command ID was already used", 409). Once the first review is retired, reusing that id for a different live review returns `prior`. `guided_action` then projects the request's own review, writes nothing and reports success. The notice `acknowledge` and `stop` paths also skip their write. Scratch probe (not committed): reveal with command id `cmd-0` on review A, retire A, then `guided_action(..., other_review, 1, 0, "reveal", command_id="cmd-0")` returns `phase=question, version=0`, the same as before, with no receipt for the second review. With a fresh id, the control moves to `comparison, 1`. Before retirement, the same reuse is a 409. This only happens if the client reuses a UUID across reviews, but it is an idempotency regression. Fix: accept a `retired` fingerprint as a repeat only when `(prior.id, prior.revision)` matches the request's target (or, for `admit`, keep the current NotFound), and otherwise raise the 409. Add a ledger test.
- **N2 (minor), the restore-fence scrub leaves receipt fingerprints in the copy.** `fence_restored_copy` scrubs reviews that were retired in the live store (or are absent from it) by deleting guidance and blanking items and revisions. It does not set their receipt fingerprints to `retired`, so the stopped copy keeps derivable guided fingerprints until it is restored (the first sweep then scrubs them) or purged. Apply the same `UPDATE ... SET fingerprint='retired'` to the scrubbed ids. This belongs with T18 or OD-5 copy handling.
- **Nit.** The scrub `UPDATE` runs on every sweep, even when no item was retired. It is cheap but could be limited to the ids just retired plus a one-time backfill.

Checks run (fresh `DEEPTUTOR_HOME`, timeout):

- `test_study_review_native_check.py`, `test_study_review_guidance.py`, `test_study_review_notices.py`, `tests/api/test_frontend_contract_export.py`, `test_handoff_compat.py`, `test_integration.py`: 259 passed.
- `tests/api/test_continue.py`, `test_study_review_checks.py`, `test_study_review_ledger.py`, `test_study_review_learning_source.py`, `test_study_review_source.py`: 165 passed.
- `python scripts/export_frontend_contracts.py --check`: exit 0. `npm run contracts:check`: passes.
- `python scripts/check_architecture.py`: "Architecture boundaries: OK". `lint-imports`: 5 kept, 0 broken.

**Verdict: all original blocker and major findings (B1, M1, M2) are resolved.** B5 can proceed. N1 should be fixed in B6, before T13 extends `command_id` to every guided command. N2 goes to T18.
