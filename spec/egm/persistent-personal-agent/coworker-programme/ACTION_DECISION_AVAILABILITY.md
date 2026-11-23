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
