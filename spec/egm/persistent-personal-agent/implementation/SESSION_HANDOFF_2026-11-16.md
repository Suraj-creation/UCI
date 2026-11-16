# AVEN session handoff — 2026-11-16

Branch `work`, pushed. Written at commit `d02a6d3` plus this file. Read this first, then the [programme ledger](../programme/PROGRAMME_LEDGER.md).

This handoff covers three things: what is done, what remains inside Slice 3 (whole-parent accounting), and what remains of the whole AVEN programme.

## 1. Where things stand

| Piece | State | Record |
| --- | --- | --- |
| Slice 1, responsibility tracking | Implemented, reviewed, approved | [slice_01_results.md](slice_01_results.md) |
| Companion C1–C6, chat and voice surface | Implemented, reviewed, full check passes | [companion delivery](companion_interaction_delivery_2026-11-14.md) |
| N1, failure-fixture catalogue | Written (research, 95 fixtures) | [catalogue](../research/2026-11-15/failure-fixture-catalogue.md) |
| Slice 2 (N2), synthetic planner handoff | Implemented; backend independently reviewed (0 critical, 0 important open); final gates passed | [slice_02_results.md](slice_02_results.md) |
| **Slice 3 (N3), whole-parent accounting** | **Implemented and tested; review fix round, results record and final gates outstanding** (section 2) | [design and plan, revision 2](slice_03_accounting_design_and_plan_2026-11-15.md), [owner decisions](slice_03_owner_decisions_2026-11-15.md) |
| N4 to N9, operations | Not started (section 3) | — |

The product still does not execute anything real. The parent responsibility stays `waiting / execution_unavailable` and `execution_supported` is `false`. Slices 2 and 3 exercise a synthetic planner worker only: no model, provider, tool, computer or external effect exists.

## 2. Slice 3: what is done and what remains

### Done and pushed (`fc48638..d02a6d3`)

| Task | Commit | Content |
| --- | --- | --- |
| T1 | `f2fd4ee` | Pure accounting model: units, three-leg claim decision, evidence and late-evidence rules, overrun, bounds; worker protocol 1.1 fields |
| T2 | `717ad1c` | Schema level registry (1 tracking, 2 handoff, 3 accounting), level 3 tables, reservation at claim, settlement in all eight closure paths, late evidence, open-time verifier |
| T3 | `1e253b2` | Operator accounting file (validated, pinned), payer resolution by the owner, owner read |
| T4 | `2de9bbd` | Worker reports `fixture_units`; listener protocol check; public read `GET /api/responsibilities/v1/responsibilities/{id}/accounting`; contracts regenerated |
| T5 | `5a92513` | Web accounting section, lazy strings, six locales |
| T6 | `63a9214` | Five real-process tests on a level 3 store; `accounting` and `accounting-process` harness phases |
| T7 | `34bb3a5` | Browser scenario on desktop and Pixel 7 through a worker kill; `accounting-browser` phase |
| T8 (contracts part) | `d02a6d3` | Owning contracts, user guide, dated deltas |

Verification so far, on a Linux container (CPython 3.13.18, SQLite 3.53.1, Node 24, Chrome for Testing 153):

- Controller run at `d02a6d3`: `pytest tests/responsibility tests/architecture --require-qualified-storage` with the two slow process files deselected, 687 passed. Controller run at `63a9214`: `tests/responsibility/test_accounting_process.py`, 5 passed.
- Reported by the implementing agents, not re-run by the controller: full suite 709 passed at T6; harness phases `accounting`, `accounting-process`, `handoff` exit 0; `accounting-browser` exit 0 twice in a row and `handoff-browser` exit 0 at T7; `npm run check:fast` exit 0.
- Independent design review: approve with changes (1 critical, 5 important, 8 minor), all applied in revision 2. Revision 2 was not re-reviewed.
- Independent implementation review of `fc48638..63a9214`: **approve with changes, 0 critical, 2 important**. Its randomised probe (about 27,000 steps over 285 runs against a real level 3 ledger) found no conservation violation; its tamper probe showed the store refuses altered totals. Review text and probes are in `slice_03_evidence_2026-11-16.zip` (extracts to `.superpowers/sdd/slice_03_accounting/`).

### Remaining in Slice 3, in order

**Step 1. Review fix round.** A fix agent was started on this list and had changed no code when this handoff was written. If the working tree shows uncommitted changes under `deeptutor/`, `tests/` or `web/`, they are that agent's partial work: run the suite before trusting them. Each fix gets one focused regression test that fails first.

| # | Finding | Fix |
| --- | --- | --- |
| A (important) | An account with no payer, or in two payers, is reported with constraint `shared` (`accounting.py`, `waiting_constraint`), so the page says the limit is shared capacity when the cause is setup. The `shared_capacity_in_use` sentence also promises work will continue, which is false once shared units are exhausted or uncertain. | Add a `setup` constraint end to end (model, DTO, regenerated contract, `accountingModel.ts`, `AccountingSection.tsx`, six `accounting.json`). Reword the shared sentence in six languages to promise nothing. Update tests that assert the old sentences, including the browser scenario. |
| B (important) | In `ledger.py`, `_report` writes the overrun row and closure, but `_handoff_capacity` and `_worker_share` run afterwards, so a full handoff budget rolls the overrun (or late evidence, or an out-of-range record) back with no receipt. Confirmed by reading, not reproduced. | Exempt those bounded evidence writes from the two refusals while still counting them in `handoff_usage`. Test: fill the budget, then overrun. |
| C (minor) | The real worker drops an open attempt without a final `release` carrying its count on several rejection reasons, so its remainder stays uncertain although it is alive. | Send exactly one final release with the count whenever the worker still holds an identity the ledger accepts as late evidence; never after a `stale_instance` re-hello. Protocol 1.0 traffic stays byte-identical. |
| D (minor) | The payer table CHECK switches off for good after one overrun under that payer. | Keep it protecting every unit that has not overrun. If level 3 DDL changes, update the level 3 pin; levels 1 and 2 must not change. |
| E (minor) | The per-operation re-read refuses a level 1 home if an accounting file appears later. | Make code and message consistent with the pin rules, one test. |
| F (minor) | Remaining verifier gaps and small side-effects of the worker's final release listed in the review. | Fix the real defects; record why any is left. |

After the fixes, re-run the reviewer's probes (`review3/fuzz.py`, `review3/tamper.py` in the evidence archive).

**Step 2. Reconcile contracts** with the fix round (the `setup` constraint, the reworded sentences, any DDL pin change), and tidy what the contracts agent flagged: `spec/backend/services/index-c.md` still says "twelve modules" (now fourteen); `spec/backend/api-contracts.md` and `api-index.md` were edited but are not in the T8 inventory rows (record as an amendment); `spec/web/tooling.md`, `spec/FILE_MANIFEST.md` and `spec/README.md` were not updated.

**Step 3. Final gates on the finished tree**, run by the controller with nothing else running:

```
export TMPDIR=/tmp/aven-o PW_CHROMIUM_PATH=/opt/pw-browsers/chromium PATH=/opt/node24/bin:$PATH
P=/home/user/venv-uci/bin/python
DEEPTUTOR_HOME=$(mktemp -d) $P -m pytest tests/responsibility tests/architecture -q -p no:cacheprovider --require-qualified-storage
$P scripts/check_architecture.py && /home/user/venv-uci/bin/lint-imports
DEEPTUTOR_HOME=$(mktemp -d) $P -m pytest tests/api -q -p no:cacheprovider      # 7 known failures: test_partners_channel_schema.py
for ph in handoff accounting accounting-process browser companion-browser handoff-browser accounting-browser; do
  $P scripts/verify_responsibility_slice.py --phase $ph --qualified-python $P; done
(cd web && npm run check)                                                      # full, includes route budgets
```

The full `npm run check` has **not** been run since Slice 3 added web code. Route budgets are unverified for this slice; `/co-writer` has 3 KB of headroom.

**Step 4. Results record** `slice_03_results.md`, in the form of [slice_02_results.md](slice_02_results.md): what was delivered, a verification table with commit hashes, evidence per test, reviews, deviations, residuals, coverage, what is for the owner. Deviations already known:

- An out-of-range report closes the attempt (design said record only).
- File, binding and stored-row mismatches all raise `accounting_binding_mismatch`.
- An empty `payers` list is accepted; duplicate members within a payer are refused.
- `waiting` is computed only when the current assignment is queued.
- `--claim-first` is a forced first discovery pass, not a direct claim.
- `accounting-process` also re-runs the Slice 2 process group on a level 2 store; `accounting-browser` is Linux-only.
- Ten level 3 tables where the design's T2 text says nine.
- The design's five process-test names were kept, so pause and late evidence, revision and isolation are folded into three of them.
- Final English strings differ from the design's indicative ones.

**Step 5. Programme ledger**: mark Slice 3 implemented, update gates and the log.

### Slice 3 limits to state in the results record

Not covered: tokens, money, real providers; grants; anything that spends the recovery reserve; budget changes on scope revision (a revision does not refill); in-place store upgrade (owner decision S3-D2); backup and restore; Windows. A killed worker's unreported units stay uncertain with no resolution command. "Concurrent" reservations are serialised by the owner thread; simultaneous outstanding reservations are exercised at storage level only. Catalogue fixtures FX-BUD-02 and FX-BUD-03 cannot be satisfied by this slice. A level 2 store still claims without accounting: any assignment kind with real cost must require level 3.

## 3. What remains of the whole programme

No acceptance scenario A to G has been run as a whole. Each slice follows the same path: investigation against the real code, a design with owner decisions put in one round, one independent design review, implementation with few deep tests, real-process and browser evidence, an independent implementation review, a results record.

| Order | Slice | What it adds | Depends on | Owner decisions expected |
| --- | --- | --- | --- | --- |
| next | **N4** Effect intent and exact-action approval on a fake provider | Typed effects, prepared action with payload digest, one-time approval, current-authority recheck at handoff, the trusted dispatcher, unknown-outcome lookup and reconciliation, late receipts | Slices 2, 3 | Final ordering at the dispatch boundary (D06); per-operation approval matrix (D13) |
| | **N5** Read-only research and the U2 outcome | Research assignments, evidence with source locators, a separate challenge, immutable artifact versions, delivery. First real model use | N4 for delivery; Slice 3 for budgets | Model provider, spend cap, public-web egress |
| | **N6** Proactive occurrences and attention | Schedule and event identity, deduplication, bounded catch-up, quiet hours, notification outbox | Slices 2, 3 | Monitoring scope (D09) |
| | **N7** Governed memory | Specialists propose, one owner publishes; provenance, correction, deletion, derived copies | Slice 2 | Privacy and retention promises (D11, D12) |
| | **N8** Isolated computer | Real isolated browser, terminal and files; egress control; takeover; cleanup. Stop evidence for work that can act outside the owner (deferred here by S2-D3) | N4 | Provider, image, supervisor, egress boundary |
| | **N9** Surfaces | Same responsibility across web, CLI or SDK and selected channels; per-surface approval; voice continuity | N4, N6 | Surface and audience set (D13) |
| | **Operations** | In-place schema upgrade with backup and restore fencing (deferred by S3-D2), monitoring, deployment, rollback, Windows qualification | all | Release boundary |

Also still open from earlier work:

- **Planning is synthetic.** The planner emits a fixed-shape plan that nothing adopts. Real outcome planning, plan adoption, moving the parent to `planning` and `running`, specialist selection and authority envelopes are not designed.
- **Owner items from the companion delivery**: amendment 07 not individually approved; evidence is from Linux and Chrome 153, not the pinned Windows toolchain; nothing merged or deployed.
- **Owner items from Slice 2**: delivery inspection; whether the unreviewed parts (file-level plan, web, harness) need review; residuals in its results record.
- **Windows is unqualified** for Slices 2 and 3.

## 4. Working notes for the next session

- **Environment** (a fresh container has none of it): `uv venv /home/user/venv-uci --python 3.13 && uv pip install --python /home/user/venv-uci/bin/python -r requirements/dev.txt`; `cd web && PATH=/opt/node24/bin:$PATH npm ci`. Browser: `PW_CHROMIUM_PATH=/opt/pw-browsers/chromium`. Keep `TMPDIR` short (Unix socket path limit), for example `/tmp/aven-o`.
- **Private evidence** is not tracked. Extract, in order, into the repository root: `continuation_evidence_2026-11-13.zip`, `continuation_evidence_delta_2026-11-14.zip`, `continuation_evidence_delta_2026-11-15.zip`, `slice_02_evidence_2026-11-15.zip`, `slice_03_evidence_2026-11-16.zip`. Add `.superpowers/` to `.git/info/exclude`.
- **Never** read or commit `.env`, `data/` or keys. The contract exporter creates a `data/` directory in the repository unless `DEEPTUTOR_HOME` points at a temporary directory.
- **Models**: the owner's latest instruction is Fable 5.2 only, at medium or high effort. Account usage limits interrupted agents several times; resume an interrupted agent rather than starting a new one, and run one heavy agent at a time.
- **Commits**: only to `work`; no force-push; the tree should not carry failing tests. A stop hook asks for commits whenever the tree is dirty; hold in-progress agent work until it passes.
- **Owner preferences recorded this session**: do not over-plan; few, deep tests rather than broad suites; implement rapidly once decisions are made; put owner decisions in one concise round with a recommendation.
