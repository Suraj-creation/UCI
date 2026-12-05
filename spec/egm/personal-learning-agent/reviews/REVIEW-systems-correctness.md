# Goldfish review: distributed-systems correctness, security and authority

| Field | Value |
| --- | --- |
| Reviewer lens | Orchestration, proactivity, harness, remote worker and takeover, effects: leases and fencing, idempotency, transaction boundaries, crash points, stop semantics, revocation, stale clients, time, budgets, tool authority, secrets, migration and rollback |
| Documents reviewed | `ARCHITECTURE.md`, `FIRST_SLICE.md`, `EVIDENCE_MATRIX.md`, `BRANCH_RECONCILIATION.md` (all read in full); `research/R6-prior-programme-decisions.md` §4a and §5 consulted |
| Code revision | `d5c45ac` (code-equal to `b63d235`) on `work` |
| Date | 2026-11-25 |

## Verdict

**Approve with changes.** The core S1 mechanics are sound where they reuse the existing ledger: deterministic `native_request_id`, Practice's replay-first idempotency (`services/practice/storage.py:346-359` checks the request ID before the version), one `BEGIN IMMEDIATE` per ledger step, and fenced stage writes. The design correctly keeps network calls out of ledger transactions and correctly treats Practice as a separate commit point with a pending-operation record first.

One finding is a blocker. S1 performs an in-place schema upgrade and a restore-based rollback of an authoritative store while the owner-decision register tells the owner the opposite (SYSTEMS-1). Ten findings are major. Two of them are concrete defects shown by probes: the notice DDL rejects acceptance case AC-7 (SYSTEMS-2), and the per-review token bound the architecture states does not hold (SYSTEMS-6). The others are unhandled interleavings in revocation, integrity, exclusivity, stop handling, legacy cron, and the S4–S6 remote and takeover designs. None of them needs a different architecture. Each needs a stated rule, an owner decision entry, or a corrected oracle before G1.

## Method

**Read.** All four documents in full. R6 §4a (the seventeen constraints) and §5 (vocabulary).

**Code opened at HEAD** (each checked against a claim in the documents):

- `deeptutor/services/responsibility/study_review_ledger.py`: schema `:75-160`, `__init__` and `_transaction` `:236-290`, `_render` and `_capacity` `:292-335`, `guided_action` `:572-631`, `claim` and `_active` `:669-722`, usage `:740-800`, `_end_attempt`, `_stop_state` and `_fence` `:802-851`, `fence_ineligible` and `retire_expired` `:853-907`, `finish` `:909-963`, `action` `:965-1038`.
- `deeptutor/app/study_review.py`: constants `:31-33`, `_run` `:345-376`, `_work` `:399-514`.
- `deeptutor/services/practice/storage.py:334-420` (`review`).
- `deeptutor/api/routers/study_reviews.py:162-185` (`_actor`).
- `deeptutor/services/responsibility/owner.py`: `_Lifetime` `:69-95`, `study_review_ledger` `:292-319`, `start` `:320-329`, `_open` `:361-372`.
- `deeptutor/multi_user/identity.py:339-374`, `multi_user/learning_access.py:15-95`, `multi_user/context.py:10-27`.
- `deeptutor/services/cron/service.py:232-403`, `services/cron/executor.py:123-175`.
- `deeptutor/agents/_shared/tool_composition.py:255-277`, `agents/loop/pipeline.py:753-813`, `agents/question/pipeline.py:1606-1613`, `agents/research/pipeline.py:2125-2155`.
- `deeptutor/services/responsibility/occurrence_policy.py:43-80`, `api/responsibility_worker_listener.py` (grep), `.importlinter`, `scripts/check_architecture.py:220-275`.

**Commands run.**

| Command | Result |
| --- | --- |
| `cd /home/user/UCI && export DEEPTUTOR_HOME=$(mktemp -d) && timeout 300 python -m pytest tests/responsibility/test_study_review_ledger.py tests/responsibility/test_study_review_guidance.py -q -p no:cacheprovider` | `30 passed in 2.70s` [test-run] |
| `python scripts/check_architecture.py` | `Architecture boundaries: OK` [test-run] |
| `lint-imports` | `Contracts: 5 kept, 0 broken.` [test-run] |
| Probe A: `PYTHONPATH=/home/user/UCI python <scratchpad>/sysreview/probe_timeout.py` (drives the real `StudyReviewLedger` through the provider-timeout path and through repeated learner retries) | `after timeout: stop_not_confirmed`; `retry`, `cancel` and `request_changes` each `refused: Study review action is unavailable`; after the lease lapses, still `stop_not_confirmed` and `claim: None`. Retry loop: `cycle 3 status failed claims so far 12` [synthetic-run] |
| Probe B: `python3 <scratchpad>/sysreview/probe_notice_ddl.py` (FIRST_SLICE §5.1 block 3 DDL, verbatim) | A `suppressed/cap` row that keeps the taken `available_day`: `UNIQUE constraint failed: study_review_notices.owner_id, study_review_notices.available_day`. A second workspace of the same owner on the same day: the same failure [synthetic-run] |

The scratchpad is `/tmp/claude-0/-home-user-UCI/49ea7236-0992-542c-836b-78584d85bce4/scratchpad/sysreview/`. The probes write only to temporary directories.

**Interleavings constructed** (each finding names the ones it covers):

- I1: revocation between the actor check and the Practice write.
- I2: the foreground write racing the 10 s reconciler.
- I3: a review that expires while its link is pending, after the Practice write.
- I4: a second API process starting during a stage.
- I5: a provider timeout with no cancel.
- I6: repeated learner retries.
- I7: two checks due on one local day.
- I8: a remote worker revoked while it is partitioned.
- I9: an owner restart while a remote browser attempt runs.
- I10: lost contact during `owner_control`.
- I11: rollback to the pre-v3 copy after a learner cancelled a review.
- I12: DST fall-back for a standing request.

Where the design handles an interleaving, that is stated under "Interleavings the design handles" at the end.

---

## Findings

### SYSTEMS-1 (blocker): S1's in-place upgrade and restore rollback cross R6 §4a-13 and §4a-11, while OD-1 tells the owner S1 has no in-place upgrade

- **Doc and location.** ARCHITECTURE.md §16 OD-1 row, §3 rows 11 and 13, §12.7, §15.2 "Study reviews" row. FIRST_SLICE.md §5.2, §5.3, §11.2 step 4, X4.
- **Problem.**
  - OD-1's stated consequence is "S1 ships without in-place upgrade or D14". FIRST_SLICE §5.2 performs an in-place v2→v3 upgrade of the authoritative study-review store on first open, unconditionally (Q2), with no D14.
  - §3 claims §4a-13 ("fresh-only schema levels until in-place upgrade ships together with backup and restore fencing") is honored "in §15.2", but §15.2 schedules the very upgrade §4a-13 restricts.
  - The rollback restores a cut without the restore fencing of §4a-11 ("restore replays revocations and tombstones before writes resume").
  - Interleaving I11:
    1. The pre-v3 copy is written at upgrade time T0.
    2. At T1 a learner cancels a queued review, so its revision becomes `cancelled`.
    3. At T2 the operator rolls code back and restores the T0 copy.
    4. The old code's `_run` claims every `queued` revision (`study_review_ledger.py:677-688`), so the cancelled review is drafted again with a model call on the learner's material.
  - The same happens for a revision that was `stopping` and then confirmed. Erasures and receipts made after T0 are also lost. Offer rows in `learning-offers-v1.sqlite3`, which is not part of the cut, keep `accepted` dispositions that point at reviews that no longer exist. Command IDs saved in `sessionStorage` look up as 404 and prompt a resubmit.
- **Evidence.** ARCHITECTURE.md:1551 (OD-1 consequence text). FIRST_SLICE.md §5.2 step 3 and Q2. FIRST_SLICE.md §5.3 row "Code rollback below S1". R6 §4a-11 and §4a-13. `study_review_ledger.py:677-688` (claim selects `queued`). R6 §1 row S3-D2 ("fresh-only, never upgraded"). The existing v1→v2 upgrade has no owner receipt (R6 M1, BR-B12).
- **Recommended fix.**
  - Correct OD-1's text.
  - Add an explicit owner decision, for example "OD-1b: S3-D2 does not bind closed domains; the study-review store may upgrade in place with a pre-upgrade copy", which names what replaces restore fencing.
  - Specify restore fencing for the S1 rollback. Before the old code starts, a script run against the restored copy cancels every revision that is not terminal in the newer v3 file. It does this by joining on `(id, revision)` and copying `cancelled`, `blocked`, `stop_not_confirmed` and `retired_at` forward. It also deletes rows of owners erased after the cut.
  - Alternatively, start the old code with `enabled: false` until that reconciliation has run.
  - Record the offer-store dangling-reference consequence in §5.3.

### SYSTEMS-2 (major): the notice DDL rejects AC-7, and the cap is shared across workspaces that cannot see each other's notices

- **Doc and location.** FIRST_SLICE.md §5.1 block 3 and the "Notes on the DDL" bullet on the widened CHECK, §6.1.4, AC-7. ARCHITECTURE.md §13.4 and §7.9 "Notice release".
- **Problem.**
  - AC-7 expects the second notice of the day to become `suppressed/cap` "with the same `available_day`". The partial unique index `study_review_notice_daily(owner_id, available_day) WHERE available_day IS NOT NULL` makes that row impossible.
  - If the release step is written as AC-7 says, it raises `IntegrityError` on every poll for that notice. The plan never says whether release runs one transaction per notice or a batch of 16. If it is a batch, one poisoned notice stalls release for every account.
  - The index is keyed on `owner_id` only, while `GET /notices` lists the current workspace only (§6.2). A notice released in workspace A therefore permanently cap-suppresses a check in workspace B, whose Inbox never shows A's notice. Cap suppression is terminal, so B's check is never re-released.
- **Evidence.** Probe B, which ran the §5.1 DDL verbatim, returned `UNIQUE constraint failed: study_review_notices.owner_id, study_review_notices.available_day` for both cases. FIRST_SLICE.md AC-7 ("the other `suppressed/cap` with the same `available_day`"). §6.2 ("current account **and workspace**").
- **Recommended fix.**
  - Cap-suppressed rows keep `available_day = NULL`. Only a notice that was actually made `available` keeps its day, which is what the widened CHECK is for.
  - Amend AC-7.
  - State that release is one transaction per notice, and that an exception skips that notice and logs it.
  - Decide whether the cap is per account or per `(account, workspace)`. If it is per account, the cap-suppressed check in B needs at least a Continue cue, and the `why` record should say "today's reminder was used in Workspace A".

### SYSTEMS-3 (major): the revocation oracle "no write after the removal commit" cannot be verified, because removal has no commit point

- **Doc and location.** ARCHITECTURE.md §12.3 row 2 and §12.4 "Revocation". FIRST_SLICE.md §6.9 step 8, AC-8, §9.1 `write_after_revocation`, §9.6 row 2.
- **Problem.**
  - Membership removal is an edit of the pilot JSON file, or of `users.json` or a grant file. It has no transaction that can be ordered against the Practice `BEGIN IMMEDIATE` or ledger tx1.
  - Interleaving I1:
    1. The request passes `service.actor` at step 3.
    2. The operator removes the member.
    3. The port writes Practice at step 7.
    4. `_actor` re-validates and returns 404 (`study_reviews.py:168-169`).
  - The write landed after the removal, but the design declares it "valid". The oracle (§12.4: "no ledger write and no native operation after the removal commit") and the stop-the-slice alarm (§12.3, "> 0") have no defined clock to evaluate against.
  - The proposed detector, a "defensive check in `record_outcome`", runs in tx2, after the Practice write it is meant to catch.
  - The background reconciler has the same check-then-write window, through `current_account` followed by `PracticeStore.review`.
- **Evidence.** `api/routers/study_reviews.py:162-185`. FIRST_SLICE.md §6.9 step 8 ("A Practice write that completed before the revocation commit is valid"). §9.1 `study_review.write_after_revocation`. `app/study_review.py:221` (`actor` reads the profile file).
- **Recommended fix.**
  - Define the revocation point as "the first poll that observes the changed profile digest or native record", already logged as `study_review.profile_loaded`.
  - Make the guarantee "no write *initiated* after that observation", and allow at most one in-flight write per member.
  - Have the port recheck membership and native access immediately before the Practice call, inside the `to_thread` closure, and record the check time on the link.
  - Restate AC-8 and the §12.3 alarm against that definition. A literal "0 writes after revocation" is not achievable without a shared lock between the identity store and Practice.

### SYSTEMS-4 (major): three paths leave a link `refused` while Practice holds the event, and `verify` checks only the other direction

- **Doc and location.** FIRST_SLICE.md §8.1 rows "After tx1, before the Practice write" and "`ReviewConflict` with an existing event", §8.4 "Review expiry" row, §5.7 row "Outcome link, still `pending` at review expiry", §6.7 `verify`. ARCHITECTURE.md §12.4 "Duplicate effects" oracle.
- **Problem.** The oracle is "exactly one Practice event and one `recorded` link in every case". The design refuses a pending link without first asking Practice whether the event exists:
  - (a) Interleaving I1 plus I2. The foreground write lands, then the reconciler sees "definite access denial" and writes `refused/access_lost`.
  - (b) Interleaving I3. The Practice write succeeds and tx2 fails or the process dies. The review then expires before the next reconcile, and `retire_expired` moves the link to `refused/native_source_unavailable`.
  - (c) A payload mismatch on replay (an `origin` field computed differently on the two paths, see SYSTEMS-15). The link is `refused/native_conflict`, yet an event exists for that key.
  - `verify_outcome_links` reports only `recorded_missing_in_practice`, so a `refused` link with a real event is invisible to the integrity alarm. The learner also sees "Not recorded in Practice" when it was recorded.
- **Evidence.** FIRST_SLICE.md §8.1 (both rows), §5.7, §6.7 (response shape lists only `recorded_missing_in_practice`). `PracticeStore.read_event` is proposed in §6.5 but is not used before a refusal.
- **Recommended fix.**
  - Every transition `pending → refused` first calls `read_event(native_request_id)`. If an event exists, the link becomes `recorded` with Practice's stored outcome, plus a `late_after` flag for revocation.
  - Make `verify` bidirectional by adding `refused_but_present_in_practice`.
  - Add the AC-3 crash variants "kill after the Practice write, then expire", and "remove the member after the Practice write, then reconcile".

### SYSTEMS-5 (major): restart closure by incarnation assumes exclusive ownership, but nothing enforces it for the study-review store

- **Doc and location.** ARCHITECTURE.md §7.4 "Incarnation" row, §7.7 restart row, §3 row 4. FIRST_SLICE.md §8.2 "Process start".
- **Problem.**
  - `start_incarnation()` closes every open attempt of an earlier incarnation and requeues its revision "without waiting for the lease to lapse". That is safe only if the earlier incarnation is dead.
  - The only exclusivity is configuration: the topology check is `self._workers != 1` or `reload` in the same process (`owner.py:303-304`).
  - The kernel lock `owner.lock` is taken only in `_open`, which runs only when the Responsibilities mode is not `off` (`owner.py:324, 361-372`). The study review runs with Responsibilities `off` (BR-B9).
  - Interleaving I4. A second API process starts, for example during an overlapping restart, a manually started second instance, or a hung old process. It inserts incarnation k+1 and requeues the live attempt of process k. It then claims and drafts the same review again. Both processes release notices and reconcile.
  - Ledger fencing keeps the records consistent, so no corruption follows. The cost is duplicate provider spend and an attempt closed as `owner_restart` while it was alive. That contradicts §4a-4 "replacement only after confirmed stop or fencing" and the "single-process" premise the design relies on.
- **Evidence.** `owner.py:69-95` (`_Lifetime.acquire` uses `flock`), `:320-329` (`start` returns early in `off` mode), `:292-319` (`study_review_ledger` takes no lock). `api/main.py:185` (every API process starts the loop).
- **Recommended fix.**
  - Have `StudyReviewService` take a non-blocking kernel lock on `study-reviews.lock`, beside the store, before `start_incarnation()`, and hold it for the process lifetime.
  - If the lock is busy, report `unsupported_topology`, run no loop, and make writes 503.
  - Add an acceptance case: two services on one home, where the second reports busy and claims nothing.

### SYSTEMS-6 (major): the stated per-review token bound does not hold, because a learner retry resets the attempt counter

- **Doc and location.** ARCHITECTURE.md §10.5 bullet 2 ("at most 3 attempts × 2 stages × 3,072 reserved output tokens per review") and §17.2 last row. FIRST_SLICE.md §1.4 "payer ceilings" non-goal.
- **Problem.**
  - `action("retry")` sets `attempts=0` (`study_review_ledger.py:1015`). `request_changes` creates a new revision with its own three attempts.
  - The only limit is `_MAX_OPEN = 3` concurrent open reviews per member and workspace (`:34, :325-335`). There is no daily or per-review ceiling.
  - Interleaving I6, a learner pressing Retry after each failure, produced 12 claims in 4 cycles in Probe A. Spend per review is unbounded. Combined with SYSTEMS-7, held usage also accumulates with no reconciliation path.
  - This is pre-existing, but the architecture presents the bound as a fact and uses it to justify deferring payer ceilings (D10, §4a-8) to S2.
- **Evidence.** Probe A output (`cycle 3 status failed claims so far 12`). `study_review_ledger.py:72-73` (`retry` allowed from `failed`, `blocked`) and `:1013-1018`.
- **Recommended fix.**
  - Correct §10.5.
  - Add an S1 bound enforced in the reservation transaction: a per-member daily reserved-token ceiling in the study-review ledger, or a cap on retries per revision.
  - Alternatively, list the gap explicitly as an S1 risk with an operator alert on reserved tokens per member per day.

### SYSTEMS-7 (major): `stop_not_confirmed` is a dead end, a provider timeout reaches it, and S1 adds a path into it while claiming learner retry

- **Doc and location.** ARCHITECTURE.md §7.5 retry table row "`provider_unavailable` with the call possibly in flight: … learner retry after lease lapse", §7.6, §12.3 last row, §12.4 "Stop". FIRST_SLICE.md §8.2 "Process start" (`stopping → stop_not_confirmed`), Q9, §9.6 last row.
- **Problem.**
  - In `_work`, a 65 s provider timeout (`asyncio.timeout`, `app/study_review.py:397`), or any other exception while `known_ended` is `False`, calls `finish(..., stop_confirmed=False)` (`:507-513`). With no cancel involved, that path fences the revision to `stop_not_confirmed` (`study_review_ledger.py:933-940`).
  - No learner action leaves that state: `retry`, `cancel` and `request_changes` are all refused. No claim selects it, and only review expiry ends it.
  - Probe A reproduced this with the same ledger calls `_work` makes. It is a plausible cause of the Linux live run ending `stop_not_confirmed` (BR-B10), which gate G2 must clear.
  - The design leaves this path unchanged and adds a second entry through restart closure (Q9). It then alarms on `stop_not_confirmed` older than 24 h with "operator reconciliation" but defines no operator action.
  - §7.6 also counts a *local* cancel as confirmation (`known_ended`). Q9 does not count a process death as confirmation, although the provider-side outcome is identical in both cases: a model-only call with no external effect.
- **Evidence.** Probe A (`after timeout: stop_not_confirmed`; all three actions refused; `claim: None` after the lease lapses). `app/study_review.py:397, 436, 459, 507-513`. `study_review_ledger.py:72-73` (control states omit `stop_not_confirmed`).
- **Recommended fix.**
  - For a work kind whose adapter has `effect_mediation = none` and no tools (the `pinned_completion` case), treat a timeout or process death as `known_ended` for stop purposes and keep the usage `held`. Return `failed/provider_unavailable` with retry eligibility.
  - Add `stop_not_confirmed` to the `retry` and `request_changes` sources once the attempt's `expires_at` has passed.
  - Define the operator reconciliation action for the 24 h alarm.
  - Add AC-48: a provider timeout leaves the revision retryable.
  - Keep `stop_not_confirmed` as terminal-until-evidence only for work that can act outside the owner (S2-D3).

### SYSTEMS-8 (major): existing cron jobs of learning-policy accounts keep running and bypass learning policy

- **Doc and location.** ARCHITECTURE.md §15.2 "Legacy cron jobs" row ("Existing jobs keep running") and §17.4 step 5. FIRST_SLICE.md E6, T11, AC-19.
- **Problem.**
  - S1 unmounts the `cron` tool for learning-policy accounts and presents that as a child-safety step. Jobs those accounts already created, through the always-on tool (`tool_composition.py:266-276`), keep firing.
  - `_execute_chat_job` builds a `UnifiedContext` directly and calls `get_turn_engine().execute`. It skips `apply_learning_policy` (locked persona, capability check, tool blanking) and model grants (`services/cron/executor.py:123-175`).
  - E6 inventories only jobs created from Coworker. That leaves an ungoverned model path for minors in place. It conflicts with R6 §4a-15 in spirit and with the S3 child-safety gate in §17.4.
- **Evidence.** `services/cron/executor.py:133-165` (no `apply_learning_policy`; `active_capability="chat"` is fixed). BR-E3. ARCHITECTURE.md:1512.
- **Recommended fix.**
  - In S1, inventory cron jobs whose owner currently has a learning policy or `preset == "learner"`.
  - Have the cron executor refuse to run those jobs, recording `status="skipped", error="learning_policy"`, which is a one-line guard.
  - Add a test.
  - The jobs need not be deleted, which matches the "never deleted" rollback claim.

### SYSTEMS-9 (major): for remote workers, revocation and owner-restart fencing refuse the very reports that stop confirmation requires

- **Doc and location.** ARCHITECTURE.md §9.2 "Revocation", §7.6 item 3, §7.7 "Separate worker unreachable", §13.4 S2 fencing rule (`… AND owner_incarnation = ?`), §7.4 last paragraph.
- **Problem.**
  - Interleaving I8. An enrollment is revoked while its worker is partitioned. Revocation "refuses the next signed command", but stop confirmation for a separate worker "requires the worker's signed `attempt_closed` report or … a cleanup witness". A revoked worker can never confirm, so the placement stays `cleanup_required` forever (§9.5: "admits no new attempt").
  - Interleaving I9. The owner restarts while a P4 browser attempt runs. The S2 fencing rule requires `owner_incarnation = ?`, so every write and report from the still-running remote attempt is refused after the restart. The canonical `close_restart_attempts` (`ledger.py:3001`) closes open attempts at startup. That is correct for owner-mediated work, but §7.7 states the restart behaviour only for the owner-hosted executor.
  - BR-G4 already records that fencing does not extend to a separate host after restart. No skew margin is stated for remote leases (the worker's local timer against the owner's clock).
- **Evidence.** ARCHITECTURE.md:965, :684, :1478. BR-G4. R6 §4a-4 and S2-D3.
- **Recommended fix.**
  - Define a restricted command set that stays accepted after revocation and across owner incarnations: `attempt_closed`, `cleanup_witness` and `heartbeat` for an attempt already open. These are verified against the enrollment generation that opened the attempt, and they cannot create work or upload artifacts.
  - At owner restart, mark remote attempts `stop_requested`, not closed, and adopt them by fence.
  - Require the worker to self-fence when it has not renewed by `lease_expires_at − skew_margin`.
  - Add these to the S4 gate G5.

### SYSTEMS-10 (major): the takeover design does not say where input authority is enforced, or how the host fences itself on lost contact

- **Doc and location.** ARCHITECTURE.md §9.4 state table, the "Verified human control" paragraph, and the `contact_lost` rows. §14 "The host vanishes during takeover". §9.6.
- **Problem.**
  - The table assigns keyboard and pointer authority per state, but the design never says which component enforces it.
  - If viewer input flows to the session host directly (a stream channel), only the host can enforce it, and on lost contact the host cannot learn of a server-side state change.
  - Interleaving I10. During `owner_control` the host-to-owner heartbeat fails while the viewer-to-host path is still up. The owner moves to `contact_lost`, meaning "no input authority for anyone". The human keeps typing on the host, and the agent may resume if the host's agent fence was only advisory.
  - Neither "attributed to the human" nor "unaided" can be established for that period.
  - For P6, the paired personal device, the human can take physical control without any server transition at all.
- **Evidence.** ARCHITECTURE.md:996-1006, :1494. R2 C4 and F9 (the client-only takeover the design rejects; the replacement still needs an enforcement point).
- **Recommended fix.**
  - State that the session host is the input-authority enforcement point. It accepts human input only with a short-lived control token that the owner issues per control interval, and it accepts agent input only with a fenced attempt lease.
  - Both expire on host-side timers. On a missed owner heartbeat the host drops both and freezes input, failing closed.
  - For P6, any local human input closes the agent's input channel on the device and is reported as a control interval opened by the device.
  - Add I10 to the §9.6 fixture cases.

### SYSTEMS-11 (major): remote placement amends owner-approved S2-D1 and S2-D2 without naming them, and drops the replay protection the current wire has

- **Doc and location.** ARCHITECTURE.md §9.2 (`WorkerEnrollment` with Ed25519 keys, "signed commands"), §2.2 (P3 workers on separate hosts), §16 OD-15.
- **Problem.**
  - S2-D1, the loopback listener on 127.0.0.1, and S2-D2, registered HMAC-signed workers, are owner-approved and are cited in R6 §4a-6.
  - P3–P6 workers on other hosts with Ed25519 enrollment replace both. OD-15 asks only "how are remote workers enrolled, and what egress", so an owner approving OD-15 would not be told that S2-D1 and S2-D2 are being reopened.
  - The current listener rejects replays (`responsibility_worker_listener.py:61, 269`, `sequence_replayed`). §9.2 specifies no sequence, nonce, timestamp window or channel binding for the new signed commands. Neither does §9.3 `artifact_put`, beyond its fence.
- **Evidence.** R6 §1 rows S2-D1 and S2-D2. `api/responsibility_worker_listener.py:3, 51, 61, 269`. ARCHITECTURE.md:1565.
- **Recommended fix.**
  - Extend OD-15 to state "amends S2-D1 (non-loopback transport) and S2-D2 (asymmetric keys)".
  - Require mutual TLS or an equivalent channel binding.
  - Carry over the per-worker monotonic sequence and challenge from the HMAC listener into the signed envelope. Every command signs `worker_id`, `generation`, `attempt_id`, `fence`, `seq` and `issued_at`.

### SYSTEMS-12 (minor): the DST-repeat reasoning is wrong, although the behaviour is right

- **Doc and location.** ARCHITECTURE.md §6.3 "Timezone".
- **Problem.** "A DST repeat fires once, because the occurrence key is the UTC slot" (I12). A local 01:30 on the fall-back day corresponds to two distinct UTC instants, so keying on UTC would allow two firings. N6 fires once because `latest_slot` builds one candidate per local date with `fold=0`.
- **Evidence.** `occurrence_policy.py:49` (`time(hour, minute, tzinfo=zone, fold=0)`) and `:50-60`.
- **Recommended fix.** Attribute the guarantee to "one slot per local date, `fold=0`", and keep that rule as a stated invariant for the S2 product clock.

### SYSTEMS-13 (minor): the `cron` suppression sits at one of several composition sites and fails open when no user context is bound

- **Doc and location.** FIRST_SLICE.md T11 and §4.1 `agents/loop/pipeline.py` row. ARCHITECTURE.md §17.3 component row, which names `tool_composition.py`, and §8.5 enforcement points.
- **Problem.**
  - The two documents name different enforcement modules.
  - `compose_enabled_tools` appends `cron` for every caller without a built-in whitelist. That includes `agents/question/pipeline.py:1607`, which does not filter afterwards. The research pipeline does filter (`:2142-2146`).
  - The proposed predicate is `current_learning_policy() is not None`. `get_current_user()` falls back to `local_admin_user()` when no context variable is set (`multi_user/context.py:22-23`), and an admin has no policy (`learning_access.py:17-18`). Any execution path without a bound user therefore mounts `cron`.
- **Evidence.** As cited [code] [inference: no unbound turn path was traced].
- **Recommended fix.**
  - Suppress inside `compose_enabled_tools` from an explicit `owner_learning_policy` argument derived from the turn's recorded owner, so a missing context fails closed.
  - Extend AC-19 to the question pipeline.

### SYSTEMS-14 (minor): the migration reads the schema version outside its transaction, and switching to WAL fails when another connection is open

- **Doc and location.** FIRST_SLICE.md §5.2 steps 1, 4 and 7.
- **Problem.**
  - Step 1 reads `user_version` on a plain connection, but step 4 does not re-read it after `BEGIN IMMEDIATE`. A concurrent opener (see SYSTEMS-5) that saw v2 re-runs the v3 DDL after the first opener commits, fails on an existing table, and reports the store unavailable.
  - `PRAGMA journal_mode=WAL` needs no other connection open. A reader from a lingering process makes step 7 return `delete`, and the plan then raises `study_review_journal_mode` permanently.
- **Evidence.** FIRST_SLICE.md:372-378. SQLite journal-mode semantics [inference].
- **Recommended fix.** Re-read and dispatch on `(application_id, user_version)` inside the `BEGIN IMMEDIATE`. Retry the WAL switch with backoff and report `store_busy` rather than `incompatible`.

### SYSTEMS-15 (minor): the replay payload must be built only from the persisted link row

- **Doc and location.** FIRST_SLICE.md §6.5 (a different `origin` on replay raises `ReviewConflict`), §5.4 (`origin.delay_s`, `preceded_by_native`), T6.
- **Problem.**
  - Practice's replay check compares `entry_id`, `rating`, `answer` and `self_report` (`storage.py:351-359`), and S1 adds `origin`. If either path computes `delay_s` at write time, or recomputes `preceded_by_native`, the foreground and the reconciler send different payloads under one `native_request_id`.
  - That produces SYSTEMS-4 (c) and a false integrity alarm, which leads to `enabled: false`.
- **Evidence.** `services/practice/storage.py:346-359`. FIRST_SLICE.md T2 (`origin_record(review_id, revision, delay_s, preceded)`).
- **Recommended fix.** State that `answer`, `rating`, `self_report` and the full `origin` are frozen in tx1 into the link row, using `delay_seconds` and `preceded_by_native`, and that the port reconstructs the payload only from that row. Add a test where the foreground write and the reconciler write race.

### SYSTEMS-16 (minor): the erasure sweep infers deletion from absence

- **Doc and location.** FIRST_SLICE.md §8.6 erasure sweep, Q19.
- **Problem.** `read_current_native_record` correctly raises on unreadable storage (`identity.py:373-374`). However, a valid but wrong `users.json` would make every owner "absent" within 60 s, and the sweep would erase every outcome link. Examples are `{}` after a misdirected `DEEPTUTOR_HOME` or a partial auth restore. Outcome links are the 180-day measurement record (OD-5).
- **Evidence.** `multi_user/identity.py:339-374`.
- **Recommended fix.** Erase only after an owner has been absent on two sweeps at least 24 h apart, and never when more than N owners disappear in one sweep. Alternatively, key erasure on an explicit deletion tombstone written by the deletion route.

### SYSTEMS-17 (minor): lease renewal is under-specified for busy errors, and the architecture's SQL names a column that does not exist

- **Doc and location.** ARCHITECTURE.md §7.4 "Lease renewal". FIRST_SLICE.md §8.2.
- **Problem.**
  - The architecture's SQL sets `lease_expires_at = min(now + 180, expires_at)` on the revision, but `expires_at` exists on `study_review_items` and `study_review_attempts`, not on revisions. `_stop_state` reads `attempts.expires_at` (`study_review_ledger.py:815-825`), so both must move together. FIRST_SLICE says so; the architecture does not.
  - `_transaction` uses a 0.25 s busy timeout (`:272`). The plan does not say whether a busy or I/O error in `renew` counts as `lost`, which cancels a healthy stage, or is retried. Retrying is safe: two retries fit inside 180 s at a 60 s interval.
- **Evidence.** As cited.
- **Recommended fix.** Align the architecture's SQL with FIRST_SLICE. State that `renew` errors are retried at the next heartbeat, and that only a 0-row result means `lost`.

### SYSTEMS-18 (minor): worker-side code cannot import the `core` types it must implement

- **Doc and location.** ARCHITECTURE.md §8.8 last row, §9.2 (`core/placement.py`), §8.3 `remote_worker` ("declared by the enrolled worker").
- **Problem.** The `worker-isolation` contract forbids `deeptutor.workers` from importing `deeptutor.core` (`.importlinter`, `worker-isolation` contract). `HarnessCapabilities` and `WorkerEnrollment` live in `core`, so the worker must re-declare them as a wire schema. Nothing keeps the two declarations in step.
- **Evidence.** `.importlinter` `worker-isolation` contract.
- **Recommended fix.** Define a versioned JSON wire schema for the capability declaration, with a conformance test that compares it with `core.harness.HarnessCapabilities`.

### SYSTEMS-19 (minor): defects in the S2 schema sketch

- **Doc and location.** ARCHITECTURE.md §13.4 S2 block and §10.5.
- **Problem.**
  - `native_operations UNIQUE(target_owner, target_key, payload_digest)` rejects a legitimate second operation with an identical payload. An example is two checks of one Practice entry from two revisions, both answered "B" and rated `good`. The deterministic `operation_id` primary key already gives idempotency.
  - The `usage_legs.certainty` values are `reserved | settled | held`, while §10.5 says `settled | held | unknown`.
- **Evidence.** ARCHITECTURE.md:1459-1475, :1101.
- **Recommended fix.** Drop the extra UNIQUE constraint, or include `operation_id` in it. Align the enum.

### SYSTEMS-20 (minor): `request_changes` leaves two live checks, and possibly two notices, for one Practice entry

- **Doc and location.** FIRST_SLICE.md §7 "Existing offer and review controls" ("the old revision's check stays valid"), §6.5 `read_native_reviews_since` (excludes events that carry an origin).
- **Problem.** Revisions 1 and 2 each schedule a check of the same entry. The two checks produce two Practice events under different keys. A guided-check event does not count as native supersession for the other check. The outcome measures (§12.1) count two "retention" results for one item and one learner.
- **Evidence.** As cited.
- **Recommended fix.** When a later revision of the same review schedules a check, suppress the earlier revision's notice as `stale`. Alternatively, make `read_native_reviews_since` count guided-check events from other review revisions.

---

## Interleavings the design handles

| Interleaving | Why it holds |
| --- | --- |
| Crash after tx1, before or after the Practice write (AC-3) | Pending row first; `native_request_id` is deterministic; Practice checks replay before version (`storage.py:346-359`), so the reconciler's re-issue with a freshly read version returns the stored outcome. |
| Foreground and reconciler writing concurrently (I2) | Both run `BEGIN IMMEDIATE` on `chat_history.db`; the second replays. tx2 is idempotent on a terminal row. Correct as long as SYSTEMS-15 holds. |
| Two devices submitting at once | tx1 under `BEGIN IMMEDIATE`; the outcome primary key is `(id, revision)`; the second submission gets 409. |
| Stale lease holder after renewal loss | `_active` fences every checkpoint, reserve and finish (`study_review_ledger.py:715-722`). |
| A stop requested during a stage | The status becomes `stopping`, `renew` returns `stopping`, and `finish` confirms on return (`:944-946`). Covered by AC-41. |
| Cron cancel during a run | `update_if_present` closes the re-arm. No update or toggle path exists that a revision check would also need (`cron/service.py:232-299`). |
| Effects crash after provider acceptance (SD-3) | The existing S4-D1 flow is unchanged: the attempt is `unknown` and resolved by original-operation lookup only. |
| Layering of the S1 modules | Checked against `.importlinter` and `check_architecture.py:236-271`. `app.study_review_checks` must not import the ledger module (stated). `lint-imports` 5/5 kept and `check_architecture.py` OK at HEAD. |
