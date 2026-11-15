# Slice 3 design and plan: whole-parent accounting (N3)

Date: 2026-11-15. Branch `work`. Status: **design and plan candidate 1, awaiting one independent fresh-context review.** It is written against [owner decisions S3-D1 to S3-D3](slice_03_owner_decisions_2026-11-15.md) and contains no code, no test code and no applied schema. Table and column text below is a review obligation, not SQL to paste. It authorises no implementation, activation or deployment. The machine-readable [file inventory](slice_03_file_inventory.json) is part of this candidate.

Inputs: [Slice 2 design](slice_02_planner_handoff_design_2026-11-15.md), [plan](slice_02_planner_handoff_plan_2026-11-15.md) and [results](slice_02_results.md); [D10](../drafting/decisions/d10_shared_account_aggregate_ceiling.md); the REL-06/07/08 and DOM-Q rows of the formal draft (`spec/egm/design_draft.md` lines 642-702, 733-741); the [N1 failure-fixture catalogue](../research/2026-11-15/failure-fixture-catalogue.md). Code citations are `file:line` at `5643746`.

Choices this document had to make that the owner decisions and the orchestrator's model did not settle are marked **DESIGN DECISION** inline and collected in section 15.

## 1. Scope

The slice meters and bounds the synthetic planner and builds the reservation and settlement machinery that later slices charge real costs against. It is synthetic only: no provider, token, money, tool or effect exists. Nothing in it is a cost forecast or production policy; the numbers are the owner's accepted evaluation-only values (S3-D3).

The goal it serves: one accountable coworker whose total consumption per responsibility is bounded, attributable and honestly reported, across workers, tools and providers that do not exist yet. The slice proves the bookkeeping is conservative, atomic and visible on the one workload that exists.

**Stores without accounting.** A store at level 2 (handoff, no accounting file) still claims and runs the synthetic planner exactly as Slice 2 does, with no accounting. That is permitted only because the synthetic class has no real cost. Rule recorded in the owning contract: **any assignment kind with real cost (provider, tool, money, uptime or effect) requires a store at the accounting level or later; a lower-level store reports the kind unsupported and never runs it with a silent unlimited fallback** (D10:26, ES:150). No such kind exists, and the `planning_assignments.kind` CHECK admits only `synthetic_plan` (`ledger.py:332`), so the rule cannot be broken in this slice.

## 2. Units

| Unit | Class | Who measures | Per attempt reserved | Per responsibility | Per payer |
| --- | --- | --- | --- | --- | --- |
| `attempts` | owner-observed, cumulative | ledger owner (an attempt row exists) | 1 | 4, across all scope versions | none |
| `checkpoint_bytes` | owner-observed, cumulative | ledger owner (`planning_attempts.checkpoint_bytes`) | 278,528 | 1,048,576 | none |
| `fixture_units` | worker-reported, cumulative | the worker reports; the owner cannot observe | 16 | 40, of which 8 protected for recovery | 48 |
| `open_attempts` | owner-observed, concurrency | ledger owner (attempt open) | 1 | none | 1 at a time |

Owner-observed units are exact at every closure. `fixture_units` is one labelled test unit, not named after tokens or invocations. The synthetic planner reports cumulative fixture units with each checkpoint and proposal, deterministically one per planning step written in the current attempt (section 11). It exists only to exercise reported, evidenced and unknown consumption honestly.

**DESIGN DECISION 1.** The payer's "open attempts at one time" (S3-D3) is modelled as its own concurrency unit `open_attempts`, distinct from the cumulative `attempts`. It is reserved at claim and freed at every closure, never settled as consumption. Freeing it at an owner closure (expiry, restart, control, account loss) is safe for the same reason S2-D3 C allows replacement: the closure increments the fence, and a fenced synthetic worker can do nothing through the owner.

The 278,528 bytes are the derived worst case of one attempt under S2-D5: 15 progress checkpoints of 16,384 bytes plus one 32,768-byte proposal. Four worst-case attempts (1,114,112) exceed the parent's 1,048,576, so **the bytes leg can refuse a fourth attempt** when earlier attempts used much of their space. With the planner's small checkpoints this does not happen in practice; it is stated so nobody reads the number as four guaranteed attempts.

**Operational caps stay operational.** Slice 2's 8 MiB handoff byte budget, per-worker share, queue and worker-command caps, discovery rows and interval, 3 attempts per assignment and 16 checkpoints per attempt remain operational caps (DD:700). They are not shown or described as accounting, and the existing `AttemptUsage` in the handoff view keeps its Slice 2 meaning. The per-assignment attempt cap is still checked first at claim.

## 3. Legs and conservation

A claim's single `BEGIN IMMEDIATE` transaction checks three legs and commits all of them or none (REL-06/07):

| Leg | Scope | Units charged | Basis |
| --- | --- | --- | --- |
| Attempt reservation | the new attempt | `attempts` 1, `checkpoint_bytes` 278,528, `fixture_units` 16, `open_attempts` 1 | worst case per attempt |
| Parent allowance | `(account_id, workspace_id, responsibility_id)`, every scope version | `attempts`, `checkpoint_bytes`, `fixture_units` | pinned accounting file |
| Payer ceiling | the payer resolved for the parent's account | `open_attempts`, `fixture_units` | pinned accounting file |
| Grant | none | none | **not applicable**: no grants exist; the responsibility was admitted by its user. Recorded on every reservation as `grant_leg = 'not_applicable'`. |

The parent leg is keyed by responsibility, not by assignment. Slice 2 resets attempt counting per scope version (`planning_assignments` is unique per scope version, `ledger.py:341`; a revision inserts the next assignment with `attempt_count=0`, `ledger.py:1480-1486`). For accounting that reset is closed: the allowance belongs to the responsibility and survives revisions.

**Conservation (REL-07), per limit and unit, at every admitted reservation:** `settled + reserved + held_unknown ≤ ceiling`, where `reserved` is the exposure of open attempts (the larger of reserved and consumed) and `held_unknown` the unreported remainder of attempts closed without the worker. For parent `fixture_units` the ceiling for forward work is `allowance − recovery reserve` (32). For `open_attempts` the inequality is `in_use ≤ ceiling`. The ledger enforces it twice: the pure decision refuses before any write, and table CHECKs (section 9) refuse a violating row. Only a recorded overrun (section 5.4) may take a parent or payer above a ceiling, and then new claims on that parent are closed.

"Concurrent" in this slice means interleaved: every worker command and control runs on the single owner thread under `G`, one worker command at a time (`owner.py:599-615`). Two workers or two parents never race inside SQLite; their commands are serialised by the owner. The tests say so.

## 4. Payer and the accounting file

### 4.1 File

**DESIGN DECISION 2.** Path `<DEEPTUTOR_HOME>/data/system/aven-accounting/accounting.json`, a sibling of the handoff registration directory; directory `0700`, file `0600`, owned by the effective uid, no symlinks or reparse points (same qualification as `config.py:305-326`; Windows has no ACL check and the guide says so). The application never writes it; the operator (harness, tests) creates it before the store's first start.

Closed shape (unknown or missing keys, duplicate keys and non-finite numbers refused; at most 64 KiB read):

| Key | Rule |
| --- | --- |
| `profile` | `"evaluation-v1-accounting"` |
| `store_id`, `instance_id` | equal to the marker's |
| `registration_digest` | equal to the handoff registration's digest; binds this file to the level 2 file it extends |
| `parent` | `{attempts, checkpoint_bytes, fixture_units, fixture_units_recovery_reserve}` |
| `attempt` | `{attempts, checkpoint_bytes, fixture_units}` |
| `payers` | list of `{payer_id, member_account_ids, ceilings: {open_attempts, fixture_units}}`; `payer_id` matches `^p_[a-z0-9-]{1,32}$`, unique |

Digest: SHA-256 of the canonical JSON of the whole validated object, as for the registration.

### 4.2 Validation of operator inputs

Ceilings are validated operator inputs, not required to equal code constants (unlike `_REQUIRED_HANDOFF_LIMITS` equality at `config.py:351`). The accepted numbers live only in test helpers, `evaluation_app.py` and the user guide. A file is refused (`invalid_accounting_file`, start refused) unless:

1. every number is an integer in `1..MAX_INTEGER` (no zero, no float, no missing value);
2. `attempt.attempts == 1`;
3. `attempt.checkpoint_bytes ≥ (checkpoints_per_attempt − 1) × checkpoint_bytes + proposal_bytes` of the bound registration (278,528 today): an owner-observed reservation below what the operational limits permit is not a worst case;
4. `fixture_units_recovery_reserve < parent.fixture_units`;
5. per attempt ≤ parent forward capacity: `attempt.attempts ≤ parent.attempts`, `attempt.checkpoint_bytes ≤ parent.checkpoint_bytes`, `attempt.fixture_units ≤ parent.fixture_units − reserve`;
6. for every payer: `open_attempts ≥ 1` and parent forward fixture capacity ≤ `ceilings.fixture_units` (32 ≤ 48);
7. every member id is in the marker's allowlist (`profile.uids`); each payer has at least one member.

**DESIGN DECISION 3.** The reserve must be at least 1 (D10:25 requires a finite reserve; zero would make the partition vacuous). An account may appear in two payers in the file: that is not a start refusal but makes the account's claims refuse as ambiguous (DD:642 "ambiguous payer mapping blocks dispatch"), so the rule is exercisable. Rule 3 is the only cross-file rule.

### 4.3 Resolution

The owner holds the validated binding and resolves the parent's account to a `PayerResolution` (`payer` with id, `none`, or `ambiguous`) before every worker command; the worker never supplies or sees a payer. The store pins the membership as rows (section 9), so the ledger cross-checks the owner's resolution against its own pin inside the transaction and discovery can filter in SQL. A mismatch between the two is an integrity failure (`incompatible_stored_context`), not a refusal.

**DESIGN DECISION 4.** Membership is pinned in the store as immutable rows, in addition to the owner-side resolution, so that discovery's capacity filter runs in one SQL statement before its `LIMIT`.

Payer membership spans an account's workspaces. It grants no visibility: every read is scoped by the caller's account and workspace exactly as detail is, and shared-payer facts appear only as "shared capacity is in use" (section 10).

## 5. Reservation and settlement lifecycle

### 5.1 Reserve at claim

`claim` is the only synthetic "dispatch". In `_worker_apply`'s claim branch (`ledger.py:1834-1858`), for a level 3 store, after the existing status, eligibility and per-assignment checks and before the attempt insert:

1. Any lapsed open attempt of this assignment has already been closed and settled earlier in the same transaction (`ledger.py:1821`, and account loss at 1831). The leg check reads the aggregates after that settlement.
2. Payer: `none` refuses `payer_unresolved`; `ambiguous` refuses `payer_ambiguous`; otherwise the pinned membership must agree.
3. `accounting.decide_claim(terms, parent_row, payer_row)` returns admit or the first failing leg, in this fixed order (**DESIGN DECISION 5**): `parent_overrun_recorded`, `parent_attempts_exhausted`, `parent_checkpoint_bytes_exhausted`, `parent_fixture_units_exhausted`, `parent_fixture_units_held_unknown`, `payer_open_attempts_in_use`, `payer_fixture_units_exhausted`, `payer_fixture_units_held_unknown`. A `_held_unknown` reason is used when the claim would fit without the held-unknown amount, so the user and the receipt say why.
4. A refusal goes through the existing `reject(reason)` path (`ledger.py:1825-1826`): a durable `rejected` worker receipt, no attempt, no leg, no aggregate change, assignment still `queued`. Never a `LedgerError` rollback, which would leave no record and re-execute on replay.
5. Admit: insert the attempt (existing), then one `accounting_reservations` row and four `accounting_legs` rows, then update the parent and payer aggregates and their revisions. `attempts` is consumed (1) at claim; the other legs start at 0.

Every refusal is decided before the first write. A fault after any insert rolls the whole transaction back, including the attempt. A replayed claim returns the original receipt before `_worker_apply` runs (`ledger.py:1741-1745`), so it is never reserved twice.

### 5.2 Record consumption as it happens

- `checkpoint_bytes`: after each applied checkpoint or passing proposal the bytes leg's `consumed` is set to the attempt's `checkpoint_bytes` (owner-observed; it cannot exceed the reservation by rule 3).
- `fixture_units`: checkpoint and proposal envelopes at level 3 carry a cumulative `fixture_units` report (section 11). After the existing sequence, size and digest checks pass, a report lower than the leg's `consumed` is refused `fixture_report_regressed`, nothing written, attempt left open (**DESIGN DECISION 6**). Otherwise a `fixture_reports` row is appended and `consumed` set to the report. A report travels only with an applied checkpoint or with a proposal, passing or rejected; a checkpoint refused for another reason records nothing (**DESIGN DECISION 7**). For a proposal the regressed check runs after the sequence check and before the size, digest and shape checks: a regressed report on a proposal is refused with nothing recorded and the attempt left open, unlike the other proposal failures, which record the report and close the attempt `proposal_rejected`. `release` carries no report: the last applied report is the evidence (**DESIGN DECISION 8**).

### 5.3 Settle in `_close_attempt`

`_close_attempt` (`ledger.py:1435-1457`) is the single closure point. At level 3 it ends with `_settle(attempt, basis)` in the same transaction as the status change, for all eight call sites:

| Call site | Basis | Evidence | `fixture_units` remainder |
| --- | --- | --- | --- |
| 1927 proposal passes | none (`succeeded`) | worker closed | released |
| 1871 `release` | `worker_released` | worker closed | released |
| 1918 proposal rejected | `proposal_rejected` | worker closed | released |
| 1633 sweep | `lease_expired_fenced` | owner closed | **held as unknown** |
| 1821 lapse found by a later command | `lease_expired_fenced` | owner closed | held as unknown |
| 1831 definite account denial | `account_access_lost` | owner closed | held as unknown |
| 1477 pause, cancel, revision | `owner_control` | owner closed | held as unknown |
| 1608 startup closure | `owner_restart` | owner closed | held as unknown |

For every leg: `settled = consumed`, and the remainder `max(reserved, consumed) − consumed` is released, except a worker-reported unit closed without the worker, whose remainder is held as unknown. Owner-observed units always release the rest (bytes are exact; `attempts` settles 1; `open_attempts` frees its slot). Held-unknown is attributed to the original attempt, never refunded, never transferred to a replacement, and keeps counting against both the parent and the payer.

Settlement is owner-originated and constant-size (four leg updates, one settlement row, two aggregate updates). It adds no refusal of its own. Inside worker transactions the existing `_handoff_capacity`/`_worker_share` checks (`ledger.py:1800-1801`) can still roll back the whole command; closure and settlement then roll back together and the sweep later completes both (the Slice 2 residual). In control (`execute`) and startup transactions nothing refuses it. Idempotency: the settlement row is keyed by the attempt identity; `_settle` is a no-op if the row exists, and `_close_attempt` only closes `status='open'` rows. Startup closure (`close_restart_attempts`, `ledger.py:1593-1613`) runs before any worker command (`owner.py:280-287`) and settles in that loop.

### 5.4 Overrun

A report above the attempt's reserved 16 is recorded, never clipped (DD:668): the leg's `consumed` takes the reported value, an `accounting_overruns` row records the first exceedance with reserved, reported, sequence and command id (**DESIGN DECISION 9**: one row per attempt; later higher reports only raise `consumed`), the parent's and payer's `overrun_count` increase and their exposure grows by the excess. New claims on that parent refuse `parent_overrun_recorded`. The current attempt is not closed (no close basis exists for it and the CHECK enum is closed) and can still finish. **DESIGN DECISION 10:** the payer is not closed by one parent's overrun; it carries the actual amount in its arithmetic, which may refuse others.

### 5.5 Held-unknown has no resolution in this slice

The receipt operation enum (`claim, checkpoint, propose_plan, release`, `ledger.py:381`) is closed, so no worker or user command can resolve held-unknown. It is visible on the accounting view and deferred to the slice that adds a lookup or evidence path. Consequence the user will see: an owner closure, including the user's own pause, cancel or revision during an attempt, leaves that attempt's unreported fixture units uncertain for the life of the store; three such closures under one payer exhaust the payer's 48 permanently.

### 5.6 Worked example with the accepted numbers

One responsibility R of `alice`, payer `p_shared` (open attempts 1, fixture units 48). Parent fixture units: allowance 40, reserve 8, forward 32. Values after each step (parent fixture units; payer fixture units in brackets).

| Step | Settled | In use | Uncertain | Remaining forward | Payer |
| --- | --- | --- | --- | --- | --- |
| Admit R | 0 | 0 | 0 | 32 | 0 used, slot free |
| Claim attempt 1 | 0 | 16 | 0 | 16 | 16 in use, slot taken |
| Checkpoint 1 reports 1 | 0 | 16 | 0 | 16 | unchanged |
| Worker killed; lease expires; sweep closes (owner closed) | 1 | 0 | 15 | 16 | 1 + 15 uncertain, slot free |
| Claim attempt 2 (resumes after checkpoint 1) | 1 | 16 | 15 | 0 | 32 held |
| Reports 1, 2, then 3 with the proposal; proposal passes (worker closed) | 4 | 0 | 15 | 13 | 19 held |
| Another responsibility of `bob` claims, is killed after 1 | — | — | — | — | 35 held |
| A third claim under `p_shared` | — | — | — | — | 35 + 16 > 48: refused `payer_fixture_units_held_unknown` |

Attempts: settled 2 of 4. Checkpoint bytes: settled is the bytes actually written, far below 1,048,576. The browser scenario (section 12) shows the first six rows in plain language.

### 5.7 Level 2 and level 3 side by side

| Behaviour | Level 2 store | Level 3 store |
| --- | --- | --- |
| Claim | Slice 2 checks only | plus payer resolution and three legs, refusals as receipts |
| Checkpoint and proposal envelope | protocol 1.0, no report | protocol 1.1, cumulative `fixture_units` required |
| Closure | Slice 2 status change | plus settlement in the same transaction |
| Discovery | queued and eligible | plus forward capacity of parent and payer |
| Accounting read | `404 accounting_unsupported` | the view of section 10 |
| `owner.lock` tail | 64 bytes | 128 bytes |

## 6. Recovery reserve

The parent's 8 protected fixture units are a partition inside its 40. Forward claims check against 32, so they cannot use it. Nothing spends it in this slice, because no maintenance, lookup or receipt path exists (`effect_certainty` is fixed `not_dispatched`, `ledger.py:354`). The only testable property is that forward work cannot use it.

**DESIGN DECISION 11.** The reserve is protected at the parent only. The payer has no protected partition; a later recovery call would be charged to the payer like any other spend and could be refused by it. A payer-level reserve is deferred with the slice that spends the reserve. The store keeps the reserve as a pinned number only; spend columns are added by that later level as a new table (**DESIGN DECISION 12**).

## 7. Exhaustion, discovery and controls

A claim that would exceed any leg is refused through `reject()` with the reason of section 5.1. To stop an exhausted assignment being re-offered and re-refused every 500 ms, discovery skips it: at level 3 `discover_candidates` (`ledger.py:1649-1663`) adds, in the SQL `WHERE` before its `LIMIT`, the same predicate `decide_claim` applies (no overrun; each parent leg has room for one worst-case attempt; the account belongs to exactly one pinned payer; that payer has a free open-attempt slot and room for 16 units). Filtering after the `LIMIT` would let permanently exhausted rows fill the 100-candidate window (`owner.py:748-750`). Exhaustion is **not** a new assignment status: the `blocked_reason` CHECK is closed (`ledger.py:335`). The assignment stays `queued` and simply is not offered.

**DESIGN DECISION 13.** The durable exhaustion record is the aggregates themselves plus any rejected claim receipts. A skipped parent has no receipt; its waiting reason is computed at read time from the durable aggregates by the same pure function (section 10), so it is always explainable.

Pause, cancel and revision keep their Slice 2 behaviour (`assignment_after_control`); they add only settlement of the closed attempt. A scope revision creates a new assignment but does **not** refill the parent allowance: the allowance is not part of the scope (`ScopeInput` is closed) and comes from the pinned file. The wish for "changed budgets on revision" is deferred to the slice that makes a budget part of an accepted scope.

The parent allowance row is created by the owner in the transaction that creates the responsibility's first assignment (`_handoff_control`, `ledger.py:1480-1486`), with the pinned values copied in; later revisions find it and change nothing (**DESIGN DECISION 14**). It is owner-originated and never refused.

## 8. Schema levels and pins (S3-D2)

### 8.1 Registry

Today: `self.schema_version = 1 if handoff is None else 2` (`ledger.py:460`) and `return statements if version == 1 else statements + _handoff_statements()` (`ledger.py:266`), so any version other than 1 silently yields version 2. Replacement:

- One ordered registry of additive steps: level 1 tracking (today's statement list moved verbatim into `_tracking_statements()`), level 2 `_handoff_statements()` (unchanged; its anchor `_registration_statements()`), level 3 `_accounting_statements()` (its anchor `_accounting_anchor_statements()`). Each level has its own pinned configuration: level 1 the marker, level 2 the registration, level 3 the accounting file.
- `_schema_statements(level=1)` concatenates steps `1..level` and raises `ValueError` for an unknown level. `_anchor_statements(level)` concatenates anchors of steps `2..level`; `_verify_schema` uses it instead of `self.schema_version == 2` (`ledger.py:656`).
- Strict prefix extension: `levels[2][:len(levels[1])] == levels[1]` and `levels[3][:len(levels[2])] == levels[2]`. A new test pins the SHA-256 of level 1 (the existing `630cfaa6…`) **and** of level 2, both captured from the unmodified file before any edit.
- DDL is additive only: tables, triggers and unique indexes, the only objects `_verify_schema`'s pattern accepts (`ledger.py:660`).
- `_verify_handoff`'s row reconciliation uses a level-aware record tuple: Slice 2's five tables at level 2 (unchanged), plus the six counted accounting tables at level 3 (**DESIGN DECISION 15**: accounting rows written after creation go through `_insert` and are charged to `handoff_usage`; the binding, payer and member rows written at creation are not counted).
- A store is created at its level and never upgraded. `store_meta.schema_version` and `PRAGMA user_version` hold the level.

| Level | Step | Anchor (first transaction) | Pinned configuration | Verifier | Expected DDL |
| --- | --- | --- | --- | --- | --- |
| 1 | `_tracking_statements()` (today's list, verbatim) | `store_meta` | marker | Slice 1 checks | hash `630cfaa6…` pinned |
| 2 | `_handoff_statements()` | plus `handoff_registration` | registration file | `_verify_handoff` | level 1 + step 2; hash pinned before edit |
| 3 | `_accounting_statements()` | plus `accounting_binding` | accounting file | plus `_verify_accounting` | level 2 + step 3 |

### 8.2 Selector and pins

**DESIGN DECISION 16.** The level is selected by which operator files exist when the store is first created: no registration, level 1; registration only, level 2; registration and accounting file, level 3. An accounting file without a registration refuses start (`accounting_requires_handoff`). `SQLiteLedger.open` gains `accounting=None`; `level = 1 if handoff is None else 2 if accounting is None else 3`. The Slice 1 marker is untouched (no accounting values in it).

| Pin | Level 3 rule | Level 1 and 2 stay exactly as they are because |
| --- | --- | --- |
| Store anchor | the first (anchor) transaction writes `store_meta`, the `handoff_registration` row and the `accounting_binding` row; an interrupted initialisation completes only with both same digests | level 1 and 2 anchors are unchanged lists |
| `owner.lock` tail | byte 0 lock; 1-64 marker fingerprint; 65-128 registration digest; 129-192 accounting digest. `_Lifetime.bind(profile, registration, accounting)` reads the tail with `read(129)` and requires it to equal the expected digests exactly. A registration-part mismatch keeps `handoff_registration_mismatch`, an accounting-part mismatch is `accounting_binding_mismatch` | with no accounting file the expected tail is exactly today's (`b""` or the 64-byte registration digest) and the existing code mapping (`owner.py:99-106`) is kept; a level 2 lock (64-byte tail) opened with an accounting file present is refused, so a level 2 home cannot be turned into level 3 |
| Per-operation re-read | `_check_registration` (`owner.py:470-478`) also re-reads the accounting file and compares its digest with the started binding (`None` means the file must be absent); mismatch `accounting_binding_mismatch`. Folding it into that one function covers all three call sites: user operations (`owner.py:400`), worker operations (534) and the sweep (569) (**DESIGN DECISION 17**) | for level 1 and 2 the extra check only requires the file to stay absent; existing tests never create it |
| Store binding | immutable `accounting_binding` row compared on open and before each claim | absent at level 1 and 2 |

### 8.3 In-place upgrade, not chosen (recorded follow-up for the operations slice with backup fencing)

Upgrading a level 2 store to level 3 would later require: separating target from stored level in `open` and `_read_meta` (accept stored ≤ target, refuse downgrade); an upgrade branch in one `BEGIN IMMEDIATE` that runs only the added steps and anchors and bumps `store_meta` and `user_version`; an `upgrading` state in the marker state machine (`read_profile`, `config.py:202-259`; `record_initialization`, 262-284) and a rewrite of the `owner.lock` tail under the exclusive lock before workers are accepted; backfilling a `parent_allowances` row for every existing parent with every pre-accounting attempt's fixture units treated as **unknown at the worst case** (no report evidence exists for them) and their bytes as observed; re-pinning files; an interrupted-upgrade fault matrix; and backup and restore fencing (D14, PERSIST-02, GF-09) so a restored image cannot revive released reservations.

## 9. Level 3 schema

Style of levels 1-2: every table `STRICT`; counters `_NONNEGATIVE` or `_RANGE`; `K` = `account_id, workspace_id, responsibility_id`; `A` = `K, scope_version, assignment_id, attempt_no` (an attempt's identity); `'immutable'` triggers.

| Table | Columns and constraints | Triggers |
| --- | --- | --- |
| `accounting_binding` (anchor) | `singleton=1` PK; `accounting_digest`, `registration_digest` (length 64); `parent_attempts`, `parent_checkpoint_bytes`, `parent_fixture_units`, `parent_recovery_reserve`, `attempt_checkpoint_bytes`, `attempt_fixture_units` `_RANGE`; `attempt_attempts CHECK(=1)`; CHECKs of rules 4-5; `payers_json`; `recorded_at` | no update, no delete |
| `accounting_payers` | `payer_id` PK; `open_attempts_ceiling`, `fixture_units_ceiling` `_RANGE`; `open_attempts_in_use`, `fixture_units_settled`, `fixture_units_reserved`, `fixture_units_unknown`, `overrun_count` `_NONNEGATIVE`; `revision _RANGE`; `CHECK(open_attempts_in_use <= open_attempts_ceiling)`; `CHECK(overrun_count>0 OR fixture_units_settled+fixture_units_reserved+fixture_units_unknown <= fixture_units_ceiling)` | id and ceilings immutable; settled, unknown, overrun non-decreasing, revision increasing; no delete |
| `accounting_payer_members` | `payer_id`, `account_id`; PK both; FK payer | no update, no delete |
| `parent_allowances` | `K` PK, FK responsibilities; pinned `attempts_allowance`, `checkpoint_bytes_allowance`, `fixture_units_allowance`, `fixture_units_recovery_reserve`; `attempts_settled`, `attempts_reserved`, `checkpoint_bytes_settled`, `checkpoint_bytes_reserved`, `fixture_units_settled`, `fixture_units_reserved`, `fixture_units_unknown`, `overrun_count`; `revision`; `created_command_id`, `created_at`, `updated_at`; CHECKs: `attempts_settled+attempts_reserved <= attempts_allowance`, same for bytes, and `overrun_count>0 OR fixture settled+reserved+unknown <= allowance − reserve` | pins immutable; settled, unknown, overrun non-decreasing; revision increasing; no delete |
| `accounting_reservations` | `A` PK, FK `planning_attempts`; `payer_id` FK; `grant_leg CHECK(grant_leg='not_applicable')`; `accounting_digest`; `state IN ('open','settled')`; `opened_at`; `settled_at`; `CHECK((state='open') = (settled_at IS NULL))` | all but state and `settled_at` immutable; settled final; no delete |
| `accounting_legs` | `A, unit` PK, FK reservation; `unit IN ('attempts','checkpoint_bytes','fixture_units','open_attempts')`; `observation IN ('owner_observed','worker_reported')` with `(unit='fixture_units') = (observation='worker_reported')`; `charges_parent`, `charges_payer` paired by unit (1,0 / 1,0 / 1,1 / 0,1); `reserved _RANGE`; `consumed`, `settled`, `held_unknown`, `released`; `state IN ('reserved','settled')`; `CHECK((state='reserved' AND settled=0 AND held_unknown=0 AND released=0) OR (state='settled' AND settled=consumed AND settled+held_unknown+released=max(reserved,consumed)))`; `CHECK(observation='worker_reported' OR held_unknown=0)`; `attempts` consumed 1, `open_attempts` consumed 0 | identity, observation, charges, reserved immutable; consumed non-decreasing; settled final; no delete |
| `fixture_reports` | `A, seq` PK, FK reservation; `reported _NONNEGATIVE`; `command_id`; `recorded_at` | no update, no delete |
| `accounting_settlements` | `A` PK, FK reservation; `close_basis` (NULL for success or one of the six bases); `evidence IN ('worker_closed','owner_closed')` paired with the basis as in 5.3; `settled_at` | no update, no delete |
| `accounting_overruns` | `A, unit` PK; `unit='fixture_units'`; `reserved`, `reported`, `seq`, `command_id`, `recorded_at` | no update, no delete |

**DESIGN DECISION 18.** Settled, unknown and overrun aggregates are non-decreasing by trigger. A later resolution of held-unknown is recorded in a new table at a later level and subtracted in its reads, so no trigger is ever dropped.

**Open-time verifier** `_verify_accounting`, run after `_verify_handoff` and refusing the store with `incompatible_stored_context` on any mismatch: the binding row equals the supplied binding and the pinned payer and member rows equal its `payers_json`; every attempt has exactly one reservation and four legs with the pinned reserved amounts; reservation `open` exactly when the attempt is open and `settled` exactly when a settlement row exists; fixture `consumed` equals the maximum report (0 if none) and bytes `consumed` equals the attempt's `checkpoint_bytes`; settled legs follow the evidence rule of their settlement row; overrun rows exist exactly for legs with `consumed > reserved`; every parent with an assignment has one allowance row with the pinned values; and every parent and payer aggregate (settled, reserved exposure, unknown, in-use, overrun count) equals the sum recomputed from the legs. A read-only start skips the restart closure, so the verifier accepts open reservations on open attempts; they settle at the next writable start (**DESIGN DECISION 19**).

## 10. What the user sees

### 10.1 Read

`GET /api/responsibilities/v1/responsibilities/{id}/accounting`, operation id `responsibility_v1_accounting_get`. Same authentication, workspace selector and optional `X-Responsibility-Context` header as detail; an unknown or cross-scope id is `404 not_found`; a level 1 or 2 store answers `404 accounting_unsupported`, outcome `not_applied` (**DESIGN DECISION 20**, mirroring `handoff_unsupported`). It is a normal read job on the owner (one read transaction, never writes). No existing DTO gains a field.

`ResponsibilityAccountingView` (strict, **DESIGN DECISION 21** for field names):

| Field | Content |
| --- | --- |
| `protocol_version`, `responsibility_id`, `observed_at`, `synthetic_exercise: true` | as the handoff view |
| `parent` | the existing `HandoffParentCut` component, read in the same transaction |
| `accounting_revision` | the allowance row's revision; never decreases |
| `units` | exactly three, in order `attempts`, `checkpoint_bytes`, `fixture_units`: `measured_by` (`owner` or `work_report`), `allowance`, `used` (settled), `in_use_now` (open exposure), `uncertain` (held unknown), `set_aside_for_recovery` (0 except fixture units), `remaining` (forward capacity, floor 0), `overrun` |
| `attempts` | this responsibility's attempts, newest first, at most `history_max`: `scope_version`, `attempt_no`, `state` (`open`, `settled`), `outcome` (`in_progress`, `reported`, `stopped_without_full_report`), and per parent-charged unit `reserved`, `consumed`, `settled`, `uncertain`, `released`, `overrun` |
| `waiting` | closed set, empty when nothing in accounting blocks new work: `attempts_used_up`, `saved_progress_space_used_up`, `test_units_used_up`, `test_units_uncertain`, `overrun_recorded`, `shared_capacity_in_use`, `no_payer`, `more_than_one_payer` |
| `constraint` | `own_allowance`, `shared` or `null` |
| `uncertain_resolution: "deferred"` | literal: nothing resolves uncertain amounts in this slice |

Payer-leg refusals of every kind collapse to `shared_capacity_in_use`. The view carries no payer id, no payer balance, no other responsibility, account, attempt or count (DD:702, DOM-Q01). `waiting` is computed by the same pure function the claim uses; it is empty while the parent is not eligible for work (the handoff section already says why).

### 10.2 Web section

Follows the handoff pattern exactly: `accountingApi.ts` (reader kept out of `api.ts`, so the sidebar chunk does not grow), `accountingModel.ts` (exact-key validator; `acceptView` discards a view older than the known parent cut or with a lower `accounting_revision` for the same cut), `accountingStrings.ts` (per-language lazy `locales/<lang>/accounting.json` under the flat `responsibilitiesAccounting.*` keys, loaded into the `app` namespace with English as per-key fallback), `useAccounting.ts` (reads only while the detail is open, at a 2 s floor, generation-guarded; `unsupported` or `denied` hides the section), `AccountingSection.tsx` mounted under the selected detail after the handoff section. Six locales in per-language lazy files; `i18n_parity.mjs` and `i18n_audit.mjs` list the new lazy bundle. No shared bundle grows; route budgets are unchanged and must still pass.

Plain language, never "worker", "lease", "fence", "payer" or "reservation". Indicative English (final text at implementation): heading "Usage and limits (test exercise)"; columns **Used**, **In use now**, **Uncertain**, **Set aside for recovery**, **Remaining for new work**; units "Tries", "Saved progress", "Test units" with the note "Test units are a stand-in measure reported by the planning exercise. They are not tokens or money." Reasons: "All tries for this responsibility have been used." / "Earlier work stopped before reporting everything it used. That amount stays counted as possibly used, so there is not enough left for another try." / "Shared capacity is in use by other work. This will continue when it is free." / "No account for usage is set up for you. Ask the operator." Per try: "Finished and reported" or "Stopped before reporting everything". Note under Uncertain: "Pausing, cancelling or changing this responsibility while work is in progress keeps the unreported part counted as uncertain. Nothing in this test version can clear it."

## 11. Worker protocol

**DESIGN DECISION 22.** Version by store level, on two DTOs only. `WorkerCommandEnvelope.protocol_version` and `HelloResult.protocol_version` accept `"1.0"` or `"1.1"`; every other worker message stays `"1.0"`. A level 2 owner answers `hello` with `"1.0"` and requires 1.0 envelopes; a level 3 owner answers `"1.1"` and requires 1.1 envelopes. `Checkpoint` and `ProposePlan` gain `fixture_units: NonnegativeInteger | None = None`, required exactly at 1.1 and forbidden at 1.0 by a model validator. A mismatch is refused by the listener as `worker_protocol_mismatch` (422, not applied, no receipt). `WorkerCommandResult`, `WorkerLimits`, `AttemptUsage` and the handoff view gain nothing, so level 2 traffic is byte-identical. The fingerprint (`handoff.worker_command_fingerprint`) is unchanged for 1.0 envelopes; for 1.1 it is `{v:2, …, fixture_units}`, so a replay with a different report is a `command_conflict`.

The real worker (`client.py`, `run.py`) keeps the protocol from `hello`. At 1.1 it counts one fixture unit per planning step it writes in the current attempt and sends the cumulative count with each checkpoint and the proposal: a fresh attempt reports 1, 2, 3, then 4 with the proposal; an attempt resuming after verified checkpoint 1 reports 1, 2, 3 (**DESIGN DECISION 23**). The planner stays pure and unchanged. A Slice 2 worker against a level 3 store sends 1.0 envelopes and is refused closed.

A worker cannot reserve, release or settle anything. It has no such command (the operation set stays closed), cannot lower a report (`fixture_report_regressed`), cannot name a payer, and its only influence on settlement is that its own closure makes its last report evidence.

## 12. Tests

Few and deep, one focused test per property; the settlement test is the one table-driven exception the brief allows. Levels: **pure** (no database), **storage** (qualified SQLite, ledger on a test thread as owner), **owner** (in-process owner with real ledger and injected clock), **http** (ASGI app with real owner), **process** (separate owner and worker processes, Linux), **browser**.

| Property | Exact test | Level | Fixture ids |
| --- | --- | --- | --- |
| Claim decision order and held-unknown reasons | `test_claim_decision_names_the_first_failing_leg_and_unit` | pure | FX-BUD-01 |
| Accounting file bounds are validated inputs | `test_accounting_file_rules_refuse_non_qualifying_bounds` | pure | CFG-01 |
| Level DDL pinned; prefix extension | `test_level_ddl_hashes_pinned_and_each_level_extends_the_previous` | pure | GF-09 (partial) |
| All-or-nothing three-leg reservation | `test_three_leg_reservation_commits_all_or_nothing` | storage | FX-BUD-01 |
| Conservation; replay not counted twice | `test_payer_fixture_ceiling_admits_three_of_five_and_replay_counts_once` | storage | FX-BUD-01, FX-LCR-01 |
| Worker-closed attempt releases the evidenced remainder | `test_worker_closed_attempt_releases_evidenced_remainder` | storage | FX-BUD-04 (contrast) |
| Overrun recorded, not clipped | `test_report_above_reservation_is_recorded_as_overrun_and_closes_parent` | storage | DD:668 |
| Settlement in all eight closure paths | `test_every_closure_path_settles_once_in_the_closing_transaction` | storage | FX-BUD-04, FX-KIL-01 |
| Recovery reserve unusable by forward work | `test_forward_claim_cannot_use_protected_recovery_reserve` | storage | FX-BUD-04 (partial) |
| Account with no payer or two cannot claim | `test_account_without_single_payer_cannot_claim` | storage | DD:642 |
| Open-time reconciliation | `test_open_refuses_store_with_tampered_aggregate` | storage | GF-06 |
| Missing or invalid file refuses start | `test_missing_or_invalid_accounting_file_refuses_start` | owner | CFG-01 |
| Level 1 and 2 byte-compatible at run time | `test_level2_store_lock_tail_protocol_and_receipts_unchanged` | owner | — |
| Revision does not refill | `test_scope_revision_does_not_refill_parent_attempt_allowance` | owner | FX-REV-04 |
| Discovery skips exhausted parents | `test_discovery_skips_parents_without_forward_capacity_without_receipt_loop` | owner | FX-UNK-02 (analogue) |
| Planner reports one unit per step | `test_planner_reports_one_unit_per_step_written_in_the_attempt` | pure | — |
| Protocol versioned by level | `test_level3_listener_requires_reports_and_level2_refuses_them` | http | — |
| Worker can only report | `test_worker_has_no_command_to_reserve_release_or_settle` | storage | REL-08 |
| Second user cannot read | `test_second_user_cannot_read_another_users_accounting` | http | F, DOM-Q01 |
| Contention reveals nothing | `test_shared_contention_reveals_nothing_about_the_other_responsibility` | http | DOM-Q01 |
| Level 2 store has no accounting read | `test_accounting_read_on_level2_store_is_unsupported` | http | — |
| Two workers, two parents, one payer | `test_two_workers_two_parents_conserve_shared_payer` | process | FX-BUD-01, DOM-Q05 |
| Second parent waits, then proceeds | `test_second_parent_waits_for_shared_capacity_then_proceeds` | process | FX-BUD-01 |
| SIGKILL leaves uncertain units; later claim refused | `test_sigkilled_worker_units_stay_uncertain_and_block_a_later_claim` | process | FX-BUD-04, FX-KIL-01 |
| Owner restart settles | `test_owner_restart_settles_open_reservations_before_worker_commands` | process | FX-BUD-04, FX-SKL-04 |
| Control latency unchanged under load | `test_controls_meet_deadline_under_worker_load_on_accounting_store` | process | DD:697 |
| Browser, desktop and Pixel 7 | `responsibility accounting shows used, in use, uncertain and remaining through a kill` | browser | FX-BUD-04 |

Recipes the accepted numbers force (they decide whether a test can pass):

- **Three of five** (storage), FX-BUD-01 against the **payer** ceiling: the catalogue names a parent ceiling that fits three, but the accepted parent forward capacity fits only two worst-case attempts, while the payer's 48 fits three. Five parents of two accounts in one payer; each claim is admitted and then closed by lease expiry without a report, holding 16 unknown at the payer; claims 1-3 are admitted, 4 and 5 refuse `payer_fixture_units_held_unknown` with zero rows written; replaying claim 1's command id returns the original and changes no aggregate. "Concurrent" is interleaved, serialised by the owner thread.
- **All-or-nothing** (storage): each of the five leg failures arranged by legitimate history; plus a fault injected after the third leg insert, after which the attempt, reservation, legs and aggregates are all absent.
- **Reserve** (storage): attempts 1-3 each report 8 and release (24 settled, nothing uncertain; the assignment blocks at its 3), the scope is revised, and the fourth claim fits the 40 total (24 + 16) but not the 32 forward capacity: refused `parent_fixture_units_exhausted`, the protected 8 untouched.
- **Revision** (owner): forward fixture capacity is two worst-case attempts, so attempts must be worker-closed: three claims each released after one checkpoint (assignment blocked at its 3), revise, a fourth claim admitted and released, a fifth claim on the new assignment's handle refuses `parent_attempts_exhausted`, and discovery no longer offers it.
- **Discovery** (owner): an exhausted parent's handle is absent from twenty discovery calls at the interval; no new receipt is written; when a payer slot frees, the other parent's handle appears.
- **SIGKILL** (process): one kill holds 15 (report 1) and a replacement still fits, so the test kills twice on one parent (about two lease periods plus sweeps, roughly 70 s); discovery stops offering the parent; a fixture worker started with `--claim-handle` sends the third claim directly and gets a rejected receipt `parent_fixture_units_held_unknown`; the accounting view shows `test_units_uncertain` with 30 uncertain.
- **Payer wait** (process): worker A holds after checkpoint 1 on `alice`'s parent; worker B discovers nothing for `bob`'s parent; a `--claim-handle` claim on it is refused `payer_open_attempts_in_use`; `bob`'s view shows `shared_capacity_in_use` and nothing of `alice`'s; A is released and B's next discovery returns the handle and B finishes.
- **Latency** (process): Slice 2's two flood parents would share one payer slot, so at level 3 they are admitted by `alice` (payer `p_shared`) and `carol` (payer `p_solo`); the controlled parent belongs to `bob` and is never claimed; pause and resume must stay below `queue_wait_ms` with every reply 200.
- **Browser**: both projects run in one store (`browser()` bootstraps one home), so they must not share a payer: desktop signs in as `alice` (`p_shared`), Pixel 7 as `carol` (`p_solo`). Per project: admit; see allowance and remaining; worker A holds after checkpoint 1; see "In use now"; SIGKILL A; within lease plus sweep see Used 1, Uncertain 15, Remaining 16 and "Stopped before reporting everything"; worker B resumes and finishes; see Used 4, Uncertain 15, Remaining 13 and "Finished and reported". `bob` sees no section data. No `/ws`, provider or computer request. **DESIGN DECISION 24** (fixture accounts and payers for the process and browser fixtures).

Catalogued N3 fixtures not satisfiable here: **FX-BUD-02** needs children, delegation depth and fan-out; the only kind has none (one assignment per scope version). **FX-BUD-03** needs standing policies (D09, N6). Both move to those slices in the catalogue. **FX-BUD-04** is satisfied except its "exhausted recovery reserve stops new work" half: nothing spends the reserve, so what stops new work here is forward exhaustion by held-unknown.

## 13. Honest limits and coverage

Not covered: tokens, money and real providers; grants (the grant leg is recorded not applicable); maintenance spending the recovery reserve and a payer-level reserve; resolution of held-unknown (visible, deferred, permanent for the store's life); budget changes on revision; elapsed time, renewals, discovery polling and rejected commands as charged units (no qualifying worst case exists; unattributed pre-claim polling stays unpriced, A3.7); Windows (kill evidence is Linux, the file permission check is POSIX only); in-place upgrade (section 8.3); backup and restore. Evaluation stores live at most 2.5 hours.

Requirement coverage claimed if the evidence is produced, all **partial** and for the metered synthetic units only: D10 (parent, shared payer, atomic reservation, settlement, unknown not refunded, visible denial and contention); LOCAL-W12 for attempts, checkpoint bytes and fixture units across retries, replacements and revisions; LOCAL-W05 and LOCAL-W08 usage attribution per attempt; GF-06 for the legs that exist; REL-06, REL-07 and REL-08 for the attempt, parent and payer legs; DOM-Q05 (cross-parent payer conservation, no alias minting because payers are pinned) and DOM-Q06 (late or duplicate settlement once, unknown held across expiry, replacement and revision) partially. Not claimed: grant legs, DOM-Q13 and B-LR04 (reserve exhaustion stopping maintenance), FX-BUD-02, FX-BUD-03, any money or token cap, any A, C, D or E acceptance scenario.

## 14. File-level plan

### 14.1 Unified inventory

Generated from `slice_03_file_inventory.json` (ids `H001…`); it is the only implementation file list. A necessary unlisted change is an inventory amendment reviewed before the edit. Every `modify` path was checked to exist and every `create` path to be absent at `5643746`.

59 paths: 23 creates, 36 modifications, 0 deletions.

| ID | Action | Path | Task | Rationale |
| --- | --- | --- | --- | --- |
| H001 | create | `deeptutor/services/responsibility/accounting.py` | T1 | Pure accounting model: unit table and classification, AccountingTerms and payer terms, file-shape validation rules, claim decision across three legs, settlement split by closure evidence, overrun rule, forward capacity and waiting reasons; no I/O |
| H002 | create | `deeptutor/services/responsibility/accounting_models.py` | T1 | Strict DTOs: ResponsibilityAccountingView and its parts, PayerResolution (server-only); no existing model changes |
| H003 | create | `tests/responsibility/test_accounting_domain.py` | T1 | Pure tests: settlement split by evidence for every close basis, claim decision order and reasons, file validation of non-qualifying bounds |
| H004 | modify | `deeptutor/services/responsibility/ledger.py` | T2 | Ordered schema level registry (1 tracking, 2 handoff, 3 accounting); level 3 tables, anchor and verifier; reservation at claim; reports at checkpoint and proposal; settlement inside _close_attempt; allowance at admission; discovery capacity predicate; accounting read |
| H005 | create | `tests/responsibility/test_accounting_ledger.py` | T2 | DDL hash pins for levels 1 and 2 and the level 3 prefix property; all-or-nothing reservation; FX-BUD-01 three of five; worker-closed release; overrun; settlement in all eight closure paths; reserve; unresolved payer; tampered aggregate; a worker can only report |
| H006 | modify | `deeptutor/services/responsibility/config.py` | T3 | Accounting file path, qualification (0700/0600, no links), closed shape, validated operator bounds, digest, AccountingBinding with account-to-payer resolution |
| H007 | modify | `deeptutor/services/responsibility/owner.py` | T3 | Read and pin the accounting file, owner.lock second digest, per-operation re-read inside _check_registration, payer resolution before claim, worker protocol by level, accounting read port |
| H008 | modify | `tests/responsibility/conftest.py` | T3 | Helpers write_accounting(marker, registration, payers, numbers) with the accepted fixture numbers as defaults |
| H009 | create | `tests/responsibility/test_accounting_owner.py` | T3 | Missing or invalid file refuses start; level 2 lock and protocol unchanged; revision does not refill; discovery skips exhausted parents without a receipt loop |
| H010 | modify | `deeptutor/services/responsibility/handoff_models.py` | T1 | Envelope and HelloResult protocol_version 1.0 or 1.1; optional fixture_units on Checkpoint and ProposePlan, required exactly at 1.1; no field added to results, limits or the handoff view |
| H011 | modify | `deeptutor/services/responsibility/handoff.py` | T1 | Worker command fingerprint covers fixture_units only for 1.1 envelopes; 1.0 fingerprints byte-identical |
| H012 | modify | `deeptutor/api/responsibility_worker_listener.py` | T4 | Refuse an envelope whose protocol does not match the store level (worker_protocol_mismatch, not applied, no receipt) |
| H013 | modify | `deeptutor/workers/synthetic_planner/client.py` | T4 | Remember the protocol from hello; send 1.1 envelopes with fixture_units when told, 1.0 otherwise |
| H014 | modify | `deeptutor/workers/synthetic_planner/run.py` | T4 | Count one fixture unit per planning step written in the current attempt and pass the cumulative value with each checkpoint and proposal |
| H015 | modify | `deeptutor/api/routers/responsibilities.py` | T4 | GET /responsibilities/{id}/accounting with detail's auth, scope and reviewed-context rules; accounting_unsupported 404; new start refusal codes in _UNAVAILABLE |
| H016 | modify | `web/contracts/schema/openapi.json` | T4 | Regenerated by the exporter: one new path and its component schemas only |
| H017 | modify | `web/contracts/generated/api.ts` | T4 | Regenerated types for the accounting view |
| H018 | create | `tests/responsibility/test_accounting_wire.py` | T4 | Planner reports one unit per step; level 3 listener requires reports and level 2 refuses them while keeping 1.0 fingerprints |
| H019 | create | `tests/responsibility/test_accounting_http.py` | T4 | Second user cannot read another's accounting; shared contention reveals nothing about the other responsibility; level 2 store answers accounting_unsupported |
| H020 | modify | `tests/responsibility/test_integration.py` | T4 | Pinned operation-id set gains responsibility_v1_accounting_get (as Slice 2 amendment 01) |
| H021 | modify | `tests/api/test_canonical_route_surface.py` | T4 | Require the accounting path on the public app |
| H022 | modify | `tests/responsibility/test_handoff_compat.py` | T4 | Remove the accounting path and components too before comparing to the pre-Slice-2 baseline digest; baseline unchanged |
| H023 | create | `web/features/responsibilities/accountingApi.ts` | T5 | readResponsibilityAccounting kept out of api.ts so no shared chunk grows |
| H024 | create | `web/features/responsibilities/accountingModel.ts` | T5 | Exact-key validator for the accounting view and acceptView by parent cut and revision |
| H025 | create | `web/features/responsibilities/accountingStrings.ts` | T5 | Lazy per-language responsibilitiesAccounting.* bundles, same pattern as handoffStrings.ts |
| H026 | create | `web/features/responsibilities/useAccounting.ts` | T5 | Reads the view while the detail is open, at the 2 s floor, generation-guarded |
| H027 | create | `web/features/responsibilities/AccountingSection.tsx` | T5 | Plain-language section: used, in use now, uncertain, set aside for recovery, remaining, why work is waiting; no control |
| H028 | modify | `web/features/responsibilities/ResponsibilitiesPage.tsx` | T5 | Mount AccountingSection under the selected detail, after the handoff section |
| H029 | create | `web/locales/en/accounting.json` | T5 | responsibilitiesAccounting.* strings (en) |
| H030 | create | `web/locales/zh/accounting.json` | T5 | responsibilitiesAccounting.* strings (zh) |
| H031 | create | `web/locales/de/accounting.json` | T5 | responsibilitiesAccounting.* strings (de) |
| H032 | create | `web/locales/pl/accounting.json` | T5 | responsibilitiesAccounting.* strings (pl) |
| H033 | create | `web/locales/fr/accounting.json` | T5 | responsibilitiesAccounting.* strings (fr) |
| H034 | create | `web/locales/uk/accounting.json` | T5 | responsibilitiesAccounting.* strings (uk) |
| H035 | modify | `web/scripts/i18n_parity.mjs` | T5 | LAZY_BUNDLES gains accounting.json |
| H036 | modify | `web/scripts/i18n_audit.mjs` | T5 | LAZY_BUNDLES gains accounting.json |
| H037 | create | `web/tests/responsibility-accounting-model.test.ts` | T5 | Exact keys and closed sets; older parent cut or lower revision discarded |
| H038 | create | `web/tests/responsibility-accounting-section.spec.tsx` | T5 | Plain-language labels and waiting reasons, strings loaded lazily, 2 s floor, no worker or lease vocabulary |
| H039 | create | `tests/responsibility/test_accounting_process.py` | T6 | Real-process evidence: two workers two parents one payer, payer wait then proceed, SIGKILL held unknown, owner restart settles, control latency under load |
| H040 | modify | `tests/responsibility/evaluation_app.py` | T6 | bootstrap --accounting: account carol, payers p_shared {alice,bob} and p_solo {carol}, accepted numbers, file 0600 in 0700 directory |
| H041 | modify | `scripts/verify_responsibility_slice.py` | T6 | Phases accounting, accounting-process (Linux) and accounting-browser; approved_creates also reads this inventory |
| H059 | modify | `tests/responsibility/handoff_worker_fixture.py` | T6 | Option --claim-handle ID: claim one named handle without discovery and report the receipt, so a process test can show a refused claim on a parent discovery skips |
| H042 | create | `web/tests/e2e/responsibility-accounting.audit.ts` | T7 | One scenario per project through a kill: used, in use, uncertain, remaining and why work waits, in plain language |
| H043 | modify | `web/playwright.config.ts` | T7 | Projects accounting-desktop and accounting-mobile (Pixel 7) selecting only the new audit file; ignored by ui-audit |
| H044 | modify | `spec/backend/services/responsibility.md` | T8 | Level registry, level 3 tables, accounting file, units, legs, evidence rule, held-unknown, operational caps kept separate |
| H045 | modify | `spec/backend/api-responsibilities.md` | T8 | Accounting read, its errors, worker protocol 1.1 and worker_protocol_mismatch |
| H046 | modify | `spec/backend/core-workers.md` | T8 | Worker reports cumulative fixture units at 1.1 and can only report |
| H047 | modify | `spec/web/features-responsibilities.md` | T8 | Accounting section, its reader and lazy strings |
| H048 | modify | `spec/web/i18n-locales.md` | T8 | Second lazy bundle accounting.json |
| H049 | modify | `spec/web/tests.md` | T8 | New unit tests and the accounting browser projects |
| H050 | modify | `spec/web/contracts.md` | T8 | Generated contract delta: one path |
| H051 | modify | `spec/tests/backend-tests.md` | T8 | New accounting test files and harness phases |
| H052 | modify | `docs-for-user/responsibility-lifecycle-evaluation.md` | T8 | Accounting file creation, permissions and validation; what the section shows; held uncertain amounts never come back in this slice |
| H053 | modify | `spec/egm/persistent-personal-agent/acceptance_plan.md` | T8 | Dated Slice 3 delta: exercised assertions and retained obligations |
| H054 | modify | `spec/egm/persistent-personal-agent/requirements_traceability.md` | T8 | Partial coverage only: D10, LOCAL-W12 metered units, W05/W08 attribution, GF-06, REL-06/07/08 present legs, DOM-Q05/06 partial |
| H055 | modify | `spec/egm/persistent-personal-agent/workflow_state.md` | T8 | Actual Slice 3 state only |
| H056 | modify | `spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md` | T8 | N3 row: delivered scope and deferrals |
| H057 | modify | `spec/egm/persistent-personal-agent/research/2026-11-15/failure-fixture-catalogue.md` | T8 | FX-BUD-01 and FX-BUD-04 mapped to tests; FX-BUD-02 and FX-BUD-03 moved to the slices that create children and standing policies |
| H058 | create | `spec/egm/persistent-personal-agent/implementation/slice_03_results.md` | T8 | Actual commands, host, results, not-run cases and unclaimed scope |

Unchanged on purpose: `leases.py`, `access.py`, `models.py`, `lifecycle.py`, `planner.py`, `guard.py`, `deeptutor/api/main.py`, the marker and `_REQUIRED_LIMITS`, and every Slice 1 and Slice 2 test file except the six listed (`conftest.py` and `evaluation_app.py` for helpers only, `test_integration.py`, `test_canonical_route_surface.py`, `test_handoff_compat.py`, and `handoff_worker_fixture.py`, which gains only `--claim-handle`). `test_accounting_process.py` imports `Deployment` and its helpers from the unchanged `test_handoff_process.py` (the package already imports test modules this way, e.g. `test_access.py`); its `stale_write` hook stays a level 2 tool.

### 14.2 Tasks

Each task has one implementer and its own files. Write the named failing tests first, run them under the harness, implement only the listed files, rerun. No automatic commits. Dependencies: T1 → T2 → T3 → T4; T5 needs T4's generated types; T6 needs T2-T5; T7 needs T5-T6; T8 last.

**T1 — Pure accounting model, decisions and worker DTOs** (H001-H003, H010-H011). Produces: the protocol 1.1 envelope and `HelloResult` and the `v:2` fingerprint (section 11); the unit table (unit, class, charges), `AccountingTerms`, `PayerTerms`, `validate_terms(data, registration_limits)` (rules 1-7), `decide_claim(terms, parent, payer) → Admit | Refuse(reason)`, `settle_leg(unit, reserved, consumed, evidence) → (settled, held_unknown, released)`, `evidence_for(basis)`, `forward_capacity`, `waiting_reasons(...)` and the view DTOs and `PayerResolution`. Tests: `test_claim_decision_names_the_first_failing_leg_and_unit`, `test_accounting_file_rules_refuse_non_qualifying_bounds`.

**T2 — Level registry, level 3 tables and ledger accounting** (H004-H005). Before any edit, capture the level 1 and level 2 DDL hashes from the unmodified file. Produces: the registry and `_anchor_statements` (8.1); `open(..., accounting=)`; the nine tables (9); `_verify_accounting`; reservation in the claim branch (5.1); reports in checkpoint and proposal (5.2); `_settle` inside `_close_attempt` (5.3-5.4); allowance creation in `_handoff_control` (7); discovery predicate (7); `responsibility_accounting(actor, id, read_only)`. Tests: `test_level_ddl_hashes_pinned_and_each_level_extends_the_previous`, `test_three_leg_reservation_commits_all_or_nothing`, `test_payer_fixture_ceiling_admits_three_of_five_and_replay_counts_once`, `test_worker_closed_attempt_releases_evidenced_remainder`, `test_report_above_reservation_is_recorded_as_overrun_and_closes_parent`, `test_every_closure_path_settles_once_in_the_closing_transaction`, `test_forward_claim_cannot_use_protected_recovery_reserve`, `test_account_without_single_payer_cannot_claim`, `test_open_refuses_store_with_tampered_aggregate`, `test_worker_has_no_command_to_reserve_release_or_settle`. The unchanged `test_ledger.py` and `test_handoff_ledger.py` must pass in full.

**T3 — Accounting file, payer resolution and owner integration** (H006-H009). Produces: `accounting_path`, `qualify_accounting_file`, `read_accounting(home, profile, registration) → AccountingBinding | None` with `resolve(account_id)`; `_open` order (read registration, read accounting, refuse accounting without registration, `bind(profile, registration, accounting)`, `SQLiteLedger.open(..., accounting=)`); the lock tail and re-read of 8.2; payer resolution passed to `worker_execute`; `worker_protocol` for hello; `accounting(proof, id, reviewed_context)` user port; conftest `write_accounting`. Tests: `test_missing_or_invalid_accounting_file_refuses_start`, `test_level2_store_lock_tail_protocol_and_receipts_unchanged`, `test_scope_revision_does_not_refill_parent_attempt_allowance`, `test_discovery_skips_parents_without_forward_capacity_without_receipt_loop`. The unchanged `test_owner.py`, `test_handoff_owner.py` and `test_handoff_registration.py` must pass.

**T4 — Worker report, listener, public read and export** (H012-H022). Produces: listener mismatch refusal; worker client and run loop reports; the route, `_STATUS["accounting_unsupported"]=404`, `_UNAVAILABLE` gains `accounting_binding_mismatch`, `invalid_accounting_file`, `accounting_requires_handoff`; regenerated `openapi.json` and `api.ts` through the existing generators only. Tests: `test_planner_reports_one_unit_per_step_written_in_the_attempt`, `test_level3_listener_requires_reports_and_level2_refuses_them`, `test_second_user_cannot_read_another_users_accounting`, `test_shared_contention_reveals_nothing_about_the_other_responsibility`, `test_accounting_read_on_level2_store_is_unsupported`; the three modified tests keep their baselines (operation-id set gains one id; route surface requires one path; compatibility removes the new path and components before the unchanged pre-Slice-2 digest). The unchanged `test_handoff_wire.py`, `test_planner_worker.py`, `test_handoff_listener.py`, `test_handoff_http.py` must pass.

**T5 — Web section, lazy bundle and locales** (H023-H038). Produces section 10.2. Tests: `web/tests/responsibility-accounting-model.test.ts` (`rejects extra keys and unknown units or reasons`, `discards an older parent cut or lower revision`); `web/tests/responsibility-accounting-section.spec.tsx` (`shows used, in use now, uncertain, set aside and remaining in plain language`, `explains each waiting reason without worker or lease words`, `loads its strings lazily and never reads more often than every 2 s`). The four existing responsibility web suites and the three planning-handoff suites run unmodified; `i18n:check` passes.

**T6 — Real-process tests and harness phases** (H039-H041, H059). Produces: the fixture's `--claim-handle` option; `evaluation_app.py bootstrap --accounting` (adds native account `carol`; payers `p_shared` {alice, bob} and `p_solo` {carol}, each `open_attempts 1, fixture_units 48`; the accepted parent and attempt numbers; `0600` in `0700`); runner phases `accounting` (T1-T4 pytest files, zero skips), `accounting-process` (Linux only, otherwise NOT RUN and non-zero) and `accounting-browser`; `approved_creates()` also reads this inventory. Tests: the five process tests of section 12.

**T7 — Browser scenario** (H042-H043). Projects `accounting-desktop` and `accounting-mobile` (Pixel 7), reduced motion, selecting only `**/e2e/responsibility-accounting.audit.ts`, which `ui-audit` ignores. One case per project as in section 12; the harness checks worker B exits 0.

**T8 — Contracts, guide, deltas and results** (H044-H058). Owning contracts updated in the same change; the guide explains the accounting file, its validation, what the section shows and that uncertain amounts never come back in this slice; dated deltas in the acceptance plan, traceability, workflow state, programme ledger and catalogue (FX-BUD-02/03 moved); `slice_03_results.md` with host, versions, every command and count, not-run cases and unclaimed scope.

### 14.3 Verification commands and passing criteria

Not run while planning. `$q` is the qualified interpreter.

| Check | Command and expectation |
| --- | --- |
| Accounting groups | `python scripts/verify_responsibility_slice.py --phase accounting --qualified-python $q` → `test_accounting_domain.py`, `test_accounting_ledger.py`, `test_accounting_owner.py`, `test_accounting_wire.py`, `test_accounting_http.py` with `--require-qualified-storage`; zero skips |
| Accounting processes | `--phase accounting-process` → `test_accounting_process.py`; Linux; zero skips; other hosts NOT RUN, non-zero |
| Slice 2 unchanged | `--phase handoff` (model, storage, http, process) and `--phase handoff-browser` with their existing selections and counts |
| Slice 1 and companion unchanged | `--phase model`, `storage`, `http`, `browser`, `companion-browser`, unchanged |
| Contracts | `--phase contracts` then `--phase contracts --check`; only `openapi.json` and `api.ts` change; `TURN_HASHES` unchanged |
| Browser | `--phase accounting-browser --qualified-python $q` → 2 expected, 0 skipped, flaky or unexpected |
| Backend suites | `pytest tests/responsibility tests/architecture --require-qualified-storage`: all pass, Slice 2's 674 plus the new tests; `pytest tests/api` with only the known optional-package failures |
| Frontend | in `web`: `npm run test:unit -- tests/responsibility-accounting-model.test.ts tests/responsibility-accounting-section.spec.tsx`, `npm run check:fast`, then the exact `npm run check` with every route budget passing unchanged |
| Architecture | `python scripts/check_architecture.py`; `lint-imports`; no waiver |

The slice is complete only when every inventory change exists and no unlisted file changed, every phase above passes with zero skips on a named Linux host (Windows recorded not run), and an independent review finds no unauthorised behaviour.

## 15. Design decisions this candidate makes

1. Payer open attempts as a separate concurrency unit `open_attempts`, freed at every closure on the fence basis.
2. Accounting file path, permissions and closed shape, including the `registration_digest` binding field.
3. Reserve at least 1; overlapping payer membership allowed in the file and refused at claim as ambiguous; members must be allowlisted; worst-case bytes rule against the registration.
4. Payer membership pinned in the store as rows; owner resolution cross-checked; discovery filters in SQL.
5. Leg check order and the reason names, including distinct `_held_unknown` reasons.
6. A regressed report is refused with nothing written and the attempt left open.
7. Reports recorded only with an applied checkpoint or a proposal, passing or rejected.
8. `release` carries no report; the last applied report is the evidence.
9. One overrun row per attempt (first exceedance); later reports only raise consumption.
10. An overrun closes new claims on its parent only; the payer carries the actual amount.
11. Recovery reserve protected at the parent only; no payer-level reserve.
12. The reserve is a pinned number; spend columns come with a later level's new table.
13. The durable exhaustion record is the aggregates plus rejected receipts; skipped parents get a read-time reason.
14. Parent allowance created with the first assignment, never on revision.
15. Accounting rows counted in `handoff_usage` through `_insert`; creation-time pin rows not counted; level-aware record tuple.
16. Level selected by which operator files exist at creation; accounting without registration refuses start.
17. Lock tail layout (second 64-byte digest, `read(129)`, `accounting_binding_mismatch`) and the re-read folded into `_check_registration`.
18. Settled, unknown and overrun aggregates non-decreasing by trigger; later resolution in a new table.
19. A read-only start accepts open reservations; they settle at the next writable start.
20. `accounting_unsupported` as 404 on levels 1-2; three new start-refusal codes.
21. View field names, the closed waiting-reason set, no payer id, payer reasons collapsed to `shared_capacity_in_use`, reuse of `HandoffParentCut`, `accounting_revision`.
22. Protocol 1.1 only on envelopes and `HelloResult`; `worker_protocol_mismatch`; fingerprint `v:2` for 1.1.
23. Fixture units counted per step written in the current attempt (a resumed attempt reports fewer).
24. Harness phases `accounting`, `accounting-process`, `accounting-browser`; fixture account `carol`, payers `p_shared` and `p_solo`; browser projects on different payers; latency floods on different payers.

## 16. Review boundary

Review this document and its inventory as one candidate. Requested changes produce candidate 2 before implementation. The owner decisions, Slice 1 and Slice 2 records stay byte-identical. Approval of a design is final only after the owner approves; coding needs a separate go-ahead. Preparing this document ran nothing, opened no database, changed no other tracked file and made no commit.
