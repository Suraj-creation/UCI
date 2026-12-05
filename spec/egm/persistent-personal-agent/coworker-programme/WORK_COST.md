# H4 · Show limits and work cost

## Scope and approval

The native exact test-message review already has one dispatch owner and an
original charge. It omits the maximum reservation before approval, makes the
learner infer why an approved action is waiting, and surfaces only parent
totals after dispatch. GAP-22 calls for original-attempt attribution and a
unit-specific explanation of exhaustion.

Qualify the existing local `message.send` fixture as the first workload. The
receiver measures the UTF-8 canonical request, durable invocation and accepted
journal frames, and canonical fact copies as defined by its existing protocol.
These are exact **accounted bytes** for the test workload. They do not measure
total disk use. A receiver invocation consumes one **test unit** on qualified
final evidence. The operator-pinned worst case remains one attempt, one
execution slot, 278,528 accounted bytes and 16 test units. Amounts are exact
integers with scale zero, encoded as canonical decimal strings up to the
ledger's signed-integer bound. No fractional rounding is used. Pricing is
explicitly unavailable. These units convey neither provider tokens nor charges.

Use the previously approved Slice 4 operator pin and native exact review. H4
does not provision a provider or credentials, allow real spend, or widen data,
scope, standing grants or recovery. Study-review's stage reservation and the
interactive usage ledger do not authorize a canonical shared-payer reservation.
U2 and Computer have their own qualified owners and remain outside this workload.

## Design and implementation order

1. Extend the scoped exact-effect GET with an opt-in `include_cost=true`
   alongside `include_decision=true`. The new response subtype includes an
   owner-projected `work_cost` with a fixed meter revision, unavailable pricing,
   immutable attempt deadline (prospectively the current review deadline),
   maximum attempts and slots, bytes and test units with maximum, counted,
   reserved and held values, and the parent's protected test units remaining.
   The projection exposes a typed capacity refusal and the original attempt ID
   once admitted. It never contains the payer ID, its balance, member names,
   provider credentials or another work record. Legacy GETs, command shapes,
   original receipts and accounting 1.0/1.1 retain their existing shapes. An
   older backend may omit the extension. An existing qualified level 4+
   operator binding activates it, with no schema, store epoch, config or
   receiver-journal change. Document updates and older tracking-only stores
   receive their existing views.
2. Read the decision, budget and original charge from the same scoped owner
   transaction. Use the exact dispatch bounds for review, approval preflight,
   ready discovery and atomic admission. The review is an observation and does
   not reserve capacity. Keep the reject action available when a test-message
   approval would exceed a limit. If capacity changes after the read, return
   the typed rejection with the original command receipt. If it changes after
   approval, show why the approved action is waiting while its witness lives.
3. Reuse the canonical transaction that consumes the original approval and
   reserves the immutable charge against parent, permission and shared payer.
   Keep the original attempt deadline and current scope version enforced by
   the G3 final guard. At final receiver handoff verify the charge's scoped
   identity, original source, payer, permission, immutable bounds and initial
   held state against the active meter binding. No accounting rule relaxes
   G5's exact-payload check. An admitted effect is conservatively held until
   signed original evidence or the trusted zero-handoff witness apportions it.
   Expiry, restart, cancellation and a missing result cannot release it.
   Reconciliation reads the original only and spends its distinct protected
   partition. Do not introduce an owner, provider path or work command.
4. Render the quote and original amounts in the native exact Review surface,
   with explicit byte and test-unit labels and money unavailable. Preserve
   the Work Accounting section for parent totals and attribution. Display
   conservative high-water usage as counted from reports while usage is
   unknown or conflicted. Disable a
   known blocked approval, leave the refusal visible at the decision, and keep
   observation, focus and refresh read-only.

## Owning files

- `effects_models.py`, `effects_accounting.py`, `effects_store.py`,
  `ledger.py`, `owner.py` and `effects_owner.py` in the responsibility service own
  projection, admission and the final check.
- `api/routers/responsibility_effects.py` and the generated OpenAPI and
  TypeScript artifacts own the opt-in response shape.
- `effectsApi.ts`, `effectsModel.ts`, `EffectReview.tsx`, `useEffects.ts`
  and locale pairs in `web/` own read, validation, presentation and receipts.
- Existing responsibility effect/accounting tests and the native effects
  Playwright harness own regression and viewport evidence. The existing
  service and web contracts document activation and behavior.

## Acceptance matrix

| Case | Required evidence |
| --- | --- |
| Quote and approval | Real scoped native GET returns no charge before approval and exact units/limits/deadline. Actual receiver fact settles one test unit and exact bytes to the same attempt. |
| Concurrent use | Two eligible actions sharing one payer compete for one slot. A held attempt prevents another handoff. Review and command surface a scoped typed reason without exposing the other action. |
| Exhaustion and recovery | Parent attempts, byte and unit bounds are distinct. Lookup remains bounded by protected parent/payer test units, records its own charge, and cannot reissue delivery. |
| Current authority | Stale scope, changed grant/deadline or meter pin deny final handoff. Document updates, G5 payload checks, original command receipts and existing store protocols retain coverage. |
| Evidence integrity | A duplicate signed original fact settles once. Partial, contradictory, or foreign reports cannot release held usage without qualification. |
| Loss and restart | Lost reply, cancellation and restarted owner preserve the original operation, charge and held exposure. An original lookup can reconcile without double charge or another forward call. |
| Learner and privacy | Native Work/Review and Accounting are inspected at Chromium 1440, 820 and 360 CSS px and packaged Pixel 7 emulation at 412 CSS px where supported. Check exact language, focus/readability and zero inspection writes. Cross-account/workspace reads reveal no quote or balances. |

## Qualification

Live provider pricing revision, provider/model/plan,
currency, tokens, real spend limits, recovery guarantees beyond the local
receiver, Linux-only gates and physical phones require separate evidence.
The local filesystem's low-space and receiver-journal hard-cap readiness
remain separate from canonical accounting capacity. H4 reports previously
observed receiver unavailability and does not probe or reserve physical
storage during inspection.

## Verification on Windows

The closed fixture ran on Windows 11 build 26200, NTFS, 64-bit CPython
3.13.15, SQLite 3.53.1, Node 24.14.1 and npm 11.11.0. Native phases used
isolated temporary homes and synthetic identities.

| Check | Result |
| --- | --- |
| `accounting` | 45 passed. Domain, ledger, owner, wire and native HTTP. |
| `effects` | 148 passed. Quoted and settled bytes/test units, original receipts, concurrent same-payer approvals, parent-attempt exhaustion, known receiver loss, meter change and partial/conflicting evidence. |
| `effects-process` | 17 passed. Windows kernel-job/native process qualification includes interruption, durable original recovery and no forward resend. |
| Adjacent native regressions | 54 passed with the historical full-document comparator deselected. Includes the H4 wire check, tracking-only and older handoff parity, occurrence, U2 and closed Computer accounting. |
| Focused web models and selected sections | 63 passed. Combined Accounting, Review and legacy accounting models and views. |
| Static and generated contracts | Contracts export/check, backend and frontend architecture, TypeScript, Ruff, locale parity/audit and `git diff --check` passed. ESLint exited 0 with 52 warnings and 0 errors. |

Fresh-context review found two receiver-readiness errors and one usage
labeling error. The owner now records an original approval refusal when the
receiver is known unavailable. Review keeps Reject available for a current
message and shows conflicted usage as counted from reports. The reviewer
cleared those fixes and checked the bounded, read-only Playwright recovery.
The final fixture wait checks for the native retry control after either route
to the detail.

The broad adjacent native run exposed the historical full-document OpenAPI
count guard. Applying its exclusions to the exact committed G3 baseline gives
587 paths and 417 schemas, against its older 571/398 pin. H4 adds three schemas
and no route. The targeted H4
wire check verifies the opt-in query and both prior response arms without
changing the historical comparison.

An earlier effects
run hit a 503 and passed on the later full run. The first packaged browser
run was stopped for review corrections, the next stopped at the typecheck,
and the next had one unexpected mobile failure on a later document's 503
detail read. Its retained H4 rows were used for diagnosis. The harness now
checks the accepted receipt and uses the existing read-only retry once for
an observed, typed transient detail error.


The packaged `effects-browser --packaged-browser` run passed both projects
in 253.57 seconds of Playwright time with zero retries, skips or flaky cases.
It used the standalone Next runtime and Chromium 143.0.7499.4 (build 1200).
The desktop project inspected 1440, 820 and 360 CSS px. The Pixel 7 project
used 412 CSS px emulation in the same Windows browser engine. Both inspected
Review and Work Accounting, checked focus and layout, and observed zero write
requests during inspection. The real native backend restarted twice across the
two projects. The loopback-only harness reported zero outbound attempts.

A read-only check of the retained SQLite snapshot joined the two test-message
attempts to their original charges, signed receiver evidence, lookup charges
and receiver operations. Each original had one reservation event and one
receiver settlement event, one invocation and one committed effect. The
confirmed amounts were one test unit and 4,073 or 4,143 accounted bytes.
Unconfirmed exposure cleared on the original evidence. Each lookup consumed
one protected recovery unit, leaving seven. Cross-account and wrong-workspace
reads denied access to the opted-in projection.

The final synthetic evidence is retained locally under
`aven-browser-evidence-g_4ltou_` in the Windows temporary directory.
The Playwright report SHA-256 is
`bc3c82654c69ddb6b9cf312f73c72ffd1bca7541dd69ab753041a0fb84220ab2`.
The retained SQLite snapshot SHA-256 is
`64ced482bcca65bfe2bc59ace58f4b78db45fb4f7d2329b02e9805452d61a397`.
The native effect tests also cover exhaustion and refusal receipts at the
parent-attempt and shared-slot bounds. The H4 exact-review browser did not
independently hit the parent byte or test-unit exhaustion branches. Underlying
accounting coverage names both bounds.

### Linux, 2026-11-23

The closed fixture ran on Ubuntu 24.04.5 LTS, kernel 6.18.44 x86_64, CPython
3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9. Each runner phase used
its own fresh synthetic home. Chrome for Testing 153.0.8010.12 at
`/opt/pw-browsers/chromium` stood in for Playwright 1.57.0's pinned
Chromium 143 (build 1200). No source or test was changed for Linux.

| Check | Result |
| --- | --- |
| `accounting` | 45 passed. |
| `accounting-process` | 5 passed in the Linux accounting process file, then 17 passed in the unchanged `handoff-process` group on a level 2 store. |
| `effects` | 154 passed, zero skips. |
| `effects-process` | 17 passed with Linux native process groups. The runner printed NOT RUN for stronger Linux hostile-worker OS isolation and hardware power-loss/restore. |
| `effects-browser --packaged-browser` | Both projects passed in each of two runs, in 139.49 and 141.52 seconds of Playwright time. |
| `effects-browser` (development mode) | Both projects passed in each of two runs, in 184.11 and 165.75 seconds. |
| `accounting-browser` | At the base commit, both projects failed in each of two runs at the same assertion. After the follow-up audit fix, both projects passed in each of two runs against Next development mode (the phase has no `--packaged-browser` option), in 110.86 and 110.05 seconds of Playwright time. See below. |

All four `effects-browser` runs reported zero skips, unexpected results,
flaky cases or retries, and confirmed the level 4 store. Desktop checked
1440, 820 and 360 CSS px. Pixel 7 emulation checked 412 CSS px. The native
backend restarted twice in each run. The browser supplied synthetic
accounts and draft text, injected the excluded audience and attachment
fields into real requests, and substituted responses for disabled shell
GETs. File-armed flags withheld one completion, restarted the owner and,
while armed for one saved review, set the owner clock to its deadline for
that review's opted-in expiry reads.

The committed checks bound single settlement as follows. In the `effects`
phase, `test_lookup_existing_qualified_receipt_settles_query_without_duplicate_original_charge`
in `tests/responsibility/test_effects_ledger.py` asserts one evidence row
and one consumed, zero unknown test unit after an original lookup.
`test_test_message_quote_settles_to_original_native_evidence` in
`tests/responsibility/test_effects_http.py` asserts the settled charge is
tied to the original attempt with one test unit counted and none reserved
or held. In the `accounting` phase,
`test_every_closure_path_settles_once_in_the_closing_transaction` in
`tests/responsibility/test_accounting_ledger.py` covers the shared
accounting closure paths. In each `effects-browser` project, the
[effects audit](../../../../web/tests/e2e/responsibility-effects.audit.ts)
asserts that the settled message charge keeps the original attempt ID, has
one test unit counted, zero held and zero reserved, has more than zero
accounted bytes, and leaves seven protected recovery units. No committed
browser or runner check counts settlement events.

The following figures are unreproduced from the repository. They are not
runner output and not a pass criterion. A local, uncommitted read-only
query of each run's retained SQLite snapshot joined the four test attempts
to their charges. Every attempt had one reservation event and one receiver
`original_evidence` settlement event, with zero bytes or test units still
reserved or unknown. Each test message settled one test unit, with 4,143
accounted bytes on desktop and 4,073 on Pixel 7. Each document action
settled one test unit, with 3,933 and 3,863 bytes. No committed check
asserts these byte values. They support, but do not by themselves
establish, single settlement on Linux.

`accounting-browser` stopped both projects at the final request allowlist
check, line 564 of the
[accounting audit](../../../../web/tests/e2e/responsibility-accounting.audit.ts).
The page made three `GET /api/study-reviews/availability` reads that the
list does not name. Study review added that read on 2026-11-21, after the
audit's last change on 2026-11-16. The audit was unchanged and the failure
happened on the base commit, so it is not a Linux or H4 defect. It was left
unfixed in that change because widening the list would loosen the guard.

A follow-up change added exactly that path to the audit's disabled-shell
GET fixtures, beside the other sidebar shell reads. The audit answers it
with `{ enabled: false, can_prepare: false }` and the
`x-evaluation-fixture: disabled-shell` header, matches the exact path and
method, and leaves every other request and assertion unchanged. The
`accounting-browser` phase then passed both projects in each of two runs
on the same Linux host, with 2 expected and zero skipped, unexpected or
flaky results in each run, and confirmed the level 3 accounting store.
Chrome for Testing 153.0.8010.12 again stood in for the pinned Chromium 143.

**Pending** Qualification on the pinned Chromium 143 build, Firefox/WebKit, physical phones, stronger Linux
hostile-worker OS isolation, hardware power-loss/restore, live provider
pricing revision, provider/model/plan, currency, tokens, real spend limits
and recovery guarantees beyond the local receiver.
