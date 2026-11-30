# Explain when an exact action can be reviewed

Capability G1, first slice in the sealed native test-action flow. The [programme design](DESIGN.md#04--g1--explain-when-an-action-needs-a-decision) covers the wider registered-operation contract. Live provider operations remain **Pending**.

G4 extends the [opt-in detail contract](../../../backend/api-responsibilities.md#typed-availability-on-the-exact-action-read) with confirmed refusal states.

## User flow

The owner opens one saved exact test action and sees its account, target, audience and content. When the routine's quiet window prevents a decision, the same review stays readable and explains the hold. Approve and Reject stay disabled, and the screen leaves out the fresh-review action while the rule applies. When the next current read confirms the window is open and the review is still live, the same review can be approved or rejected with its existing version-bound context.

## Architecture

Today the ledger uses one pending-review query for Inbox and detail. A linked occurrence adds a current delivery-policy check, and the owner only issues a native review context when that check allows it. The detail screen sees a missing context and displays a generic stale-review message. That treats a scheduled hold as if the user must replace the review.

Return a typed decision availability on an opt-in detail read. The canonical query and linked policy still decide eligibility in the same transaction. Report `waiting_for_window` only when an otherwise current pending review is held by the linked policy's quiet window. Report `review_required` once the owner has minted the exact review context. Report `unavailable` for the remaining states. The context, account and version checks still govern every command. Other policy refusal details stay inside the owner boundary.

Use an additive response type with `include_decision=true`. The default read retains its exact existing fields. The new client accepts both strict wire shapes. It rejects a typed state that conflicts with the presence of a context or presents a historical or settled review as waiting for a window.

## Saved review expiry

Direct Work and an exact Inbox pin keep the saved test action visible when the
owner confirms its pending decision window ended. The optional
`include_review_expiry=true` read uses the same exact pending predicates and
the complementary deadline comparison. The old wire shapes keep their
existing behavior. Current authority, linked policy, outbound withholding and
original receiver history still govern what the owner can read. A current
quiet hold keeps an elapsed review unavailable until the hold clears.

The browser shows one expiry notice with the saved metadata and offers only
read navigation on the pinned route. Direct Work can still offer a deliberate
fresh review under the existing guards. The saved action has no decision
context at expiry. Inspection creates no new review, attempt or receiver work.

## Acceptance

1. Exercise the existing native routine fixture through the HTTP detail and Inbox surfaces. See the same exact action before, during and after its quiet window. The opted-in view explains the hold and carries no context during it. The legacy response shape and original Inbox eligibility stay intact.
2. Test presentation, the disabled actions, and recovery to the same review at desktop, tablet and phone-sized Chromium widths on the real AVEN page with isolated HTTP fixtures. Verify that observing the hold and reading the record again issue zero action commands.
3. Validate the generated browser contracts, parser and localizations. Record the verified test-operation scope. Live provider support and physical-device qualification remain **Pending**.

## Verified scope

**✓ Done** for the exact native test-action quiet-hours hold. Thirteen native
HTTP tests passed, including the exact action and its existing approval before,
during, and after the window. The default response retained the legacy shape.
The opted-in response explained the hold and carried no review context until
the same review became eligible. The fixture receiver recorded zero operations
from the read sequence.

Forty-eight focused browser-code tests passed, including strict parsing of both
wire shapes. The [AVEN browser audit](../../../../web/tests/e2e/action-decision-availability.audit.ts)
passed at 1440, 820 and 360 px in Chromium using isolated HTTP fixtures. Each
layout showed the exact action through a saved review link, explained the hold,
and enabled the same review after the fixture window opened. The browser issued
zero effect commands in those checks. Live provider coverage, wider decision
reasons and physical-device verification remain **Pending**.

### Linux, 2026-11-23

The host ran Ubuntu 24.04.5 LTS on kernel 6.18.44 x86_64, with CPython
3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9. Chrome for Testing
153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for Playwright 1.57.0's
pinned Chromium 143 (build 1200). No source or test was changed for Linux.

With a fresh `DEEPTUTOR_HOME`, `tests/responsibility/test_occurrences_http.py`
passed 11 tests with `--require-qualified-storage`, including the quiet-hours
case. That file collects 11 cases at this commit: 8 test functions, two of
them parametrized. The Windows count of thirteen came from a selection this
document does not name, and the tests have changed since, so the two counts
are not comparable. The [browser audit](../../../../web/tests/e2e/action-decision-availability.audit.ts)
ran in the `ui-audit` project against Next development mode. It passed 3 of
3 tests at 1440, 820 and 360 px in each of two runs, with zero retries. Every
API response in that audit is a route fixture, including the hold and its
clearing.

Saved review expiry ran in the native `effects` phase, which passed 154
cases, and in `effects-browser`. The packaged and development-mode phases
each passed both projects in two runs, with zero skips, unexpected results,
flaky cases or retries. Desktop checked 1440, 820 and 360 px and Pixel 7
emulation checked 412 px. The audit's retained observations show that, for
both the saved message and the saved document, each project issued zero effect and zero parent commands during the expiry
inspection. While armed for one saved review, a file-armed fixture set the
owner clock to its deadline for that review's opted-in expiry reads only. The
same audit also supplied synthetic accounts and draft text, injected the
excluded audience and attachment fields into real requests, substituted
disabled-shell GET responses and used file-armed lost-result and restart
flags. The native backend, SQLite owner and fake receiver were real.

**Pending** Qualification on the pinned Chromium 143 build, a packaged run
of the quiet-hours audit, Firefox/WebKit, physical devices, stronger Linux
hostile-worker OS isolation, hardware power-loss/restore, live provider
coverage and wider decision reasons.
