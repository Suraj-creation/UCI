# G5 · Review what would leave AVEN

## Approved implementation scope

The native Slice 4 synthetic message is the sole outbound operation in this increment. Reuse the exact review, scoped history, Inbox decision and original receipt. Keep document updates on their existing path. A test effect changes the local fake receiver journal. Live delivery, attachment delivery and generalized screening require their own policy approval and qualification.

## Payload, decision and review

- The recipient and audience are exact lowercase test identifiers and an account-catalogue pair. There is no case folding, address inference, substitution or default audience. The current native workspace and permission bind that pair to the action. Subject and body are complete UTF-8 strings. Preserve spaces, line endings and Unicode code points. Inspect the parsed field values without rewriting them. Identity stays the existing sorted, compact UTF-8 JSON and SHA-256 over the full canonical action and context.
- The synthetic policy accepts plain subject/body text and the existing generated N6 notice. In either text field a reserved `[[aven-` class prefix, matched case-insensitively, holds the entire message. The covered fixture classes include `[[aven-private]]`, `[[aven-secret]]` and unrecognized reserved labels. An empty or whitespace-only body and unsupported control/format characters hold the message. Permit tab and line feed and an ordinary CRLF line ending. These are fixture rules. They give no assurance about unlabelled protected text or production data.
- Identify the effective outbound policy by the explicit rule revision and pinned effects binding digest. A rule change increments its revision. Bind that identity into the native review token and the in-memory original-session witness. A change after a decision but before consumption requires a fresh review. A change after admission stops at the next receiver cut and preserves the original attempt and its evidence.
- The sealed message has no attachment slot and has no qualified attachment transport. An explicit attachment-shaped request receives a typed refusal and leaves no forward record. Unknown fields fail closed. Select a text-only draft and submit it explicitly. An in-app artifact download or an immutable N6 notice that mentions a report digest does not supply scoped attachment bytes, their revision or their delivery proof. No URL, path, artifact or provider lookup is performed for a refused field.
- A normal review shows account, recipient, audience, subject and complete body as inert text, with a clear text-only boundary. The native form keeps an explicitly entered draft on refusal and offers a way back to the text. A correction is a deliberate submission. A revision adopts newly prepared bytes, displays a new digest and requires a new exact decision. Current content refusals keep protected fields out of the decision projection. Scoped permitted history remains read-only. Saved text that a later rule withholds can still have authorized history metadata and original attempt evidence. Original operation states, report access and quiet-hours decisions retain their own authority.

## Owning path and implementation order

1. Trace authenticated and bounded command input in `responsibility_effects.py`. Keep the closed draft/canonical models. Map an explicit attachment field before owner application without returning its value or altering the default effect-detail shape.
2. Put the finite policy alongside canonical identity in `effects.py`. Apply it in `effects_store.py` before request/revision storage, worker materialization/adoption, current detail/Inbox eligibility, renewal, decision and admission. The linked notice enters this same store through `ledger.py:_prepare_occurrence_fake`, and `occurrence_store.py` still verifies the original notice digest and exact bytes. Preserve legacy serialization and the exact read-only operation lookup.
3. Bind the policy revision in `effects_owner.py` to the original native witness. At both receiver cuts, after rechecking the current registration, scope and session, compare the admitted bytes with the current immutable intent/action, parent cut and permission. Reapply policy and linked-notice checks. The fake receiver checks canonical encoding, digest and destination independently and applies the content policy for forward acceptance. Keep the existing commit-before-handoff and evidence rules. For a failed message, retain the signed fact and invocation identity without storing the draft in the receiver journal's nonmutating record. Read earlier full-action records for original recovery.
4. Extend the opt-in decision parser, existing form/review and locale messages in `web/features/responsibilities`. Use the existing form to revise and the existing history and original result routes to inspect. For a held immutable notice, focus the saved details. Refresh the current side of an open comparison under the same scoped read. Generate contracts only for the changed opt-in decision/error contract.

## Test matrix

| Case | Owner and HTTP proof | Browser proof |
| --- | --- | --- |
| Eligible message | Exactly one admission and receiver mutation, canonical digest and original receipt agree. Scoped data is isolated. | Full inert subject/body and the exact recipient, audience and account. Review action reachable by keyboard. |
| Outbound hold | Labelled content, unsupported attachment, wrong audience, foreign account/workspace and invalid shape are refused without a receiver call or effect. Responses and logs omit withheld input. | Server-confirmed refusal and working revision path. |
| Revision | Rejected revision preserves the original. One-byte eligible revision changes digest, invalidates prior approval, preserves permitted history and sends only after a new decision. | Explicit change, readable old and new versions, deliberate approval. |
| Authority and policy cut | Change effective revision before consumption and during each receiver cut. Show zero calls/effects before invocation, one/zero after recorded invocation, and original-only replay and uncertain-outcome recovery. | Original route retains distinct decision and recovery states. |
| Legacy and parallel paths | Unchanged canonical bytes and N6 notice verification. Worker cannot adopt different bytes; scoped document effects and original lookup retain behavior. | Existing decision and reconciliation routes continue to work. |

Run focused native regressions, serial Windows packaged phases and structural checks. Qualify Chromium at 1440, 820 and 360 px plus packaged Pixel 7 emulation. Record actual coverage, including any fixture-driven UI case, after verification. Physical devices, additional platforms and engines, inspectable attachment delivery, generalized classification and a live provider remain **Pending**.


## Verified scope

**✓ Done** for the exact native fake text message and attachment refusal.
Windows 11 build 26200, 64-bit CPython 3.13.15 and SQLite 3.53.1 passed 137
packaged `effects` cases. Native tests compare the canonical digest against
the reviewed payload and the signed receiver fact, recover the original
receipt, and prove that an explicit one-byte revision needs a new approval.
Refused text and attachment cases record zero calls and zero effects. The
policy and altered-payload cuts before invocation record zero calls and zero
effects. The policy cut after invocation records one call and zero effects.
Original checks and replays preserve those facts without another call.
The late-refusal journal keeps the signed evidence without the withheld text.
The focused domain, ledger, owner, HTTP, receiver and occurrence selection
passed 118 cases. These cases overlap the packaged suite. They include an
audience registered only to a different account, an immutable notice hold,
an expired approval whose text is withheld and a policy change at the actual
invocation write. The 53 browser model and component cases passed, including
comparison refresh when a current payload becomes withheld. Backend and
frontend architecture, TypeScript, generated contracts, focused Ruff and
ESLint, locale parity and `git diff --check` passed.

Both packaged `effects-browser` projects passed in Windows Chromium
143.0.7499.4 with zero skips or retries. The desktop viewport checks ran at
1440, 820 and 360 px. Pixel 7 emulation ran at 412 px. Both projects entered
the labelled synthetic text in the editor. The attachment and excluded
audience cases injected request fields into real HTTP, which returned the
actual refusal. They checked readable reasons, keyboard focus, an explicit
one-byte revision, read-only history, exact current text, Inbox review,
and original-outcome recovery after a process restart. Each project recorded
zero calls and effects for the refused requests, and one call and one effect
for the approved revised message. The separate document action in each
project recorded one call and zero effects. Policy-change and payload-change
cuts were exercised in native tests. The final run needed neither a
Playwright retry nor the read-only access retry. Earlier browser runs
stopped on preparer availability or the access screen and are excluded from
the passing evidence.
[Browser audit](../../../../web/tests/e2e/responsibility-effects.audit.ts)

The final packaged `effects-process` run passed all 17 Windows
kernel-job cases. It exercised the separate preparer and owner processes,
crashes and original-only recovery. Earlier process runs hit owner hello,
startup or parent-admission failures and are excluded from the passing
evidence.

### Linux, 2026-11-23

The host ran Ubuntu 24.04.5 LTS on kernel 6.18.44 x86_64, with CPython
3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9. Each runner phase used
its own fresh synthetic home. `effects` passed 154 cases with zero skips.
`effects-process` passed all 17 cases using Linux native process groups.
The runner printed NOT RUN for stronger Linux hostile-worker OS isolation and
hardware power-loss/restore. No source or test was changed for Linux.

`effects-browser --packaged-browser` passed both projects in each of two
runs, in 139.49 and 141.52 seconds of Playwright time. The default
development-mode `effects-browser` also passed both projects in each of two
runs, in 184.11 and 165.75 seconds. All four runs reported zero skips,
unexpected results, flaky cases or retries, and the runner confirmed the
level 4 store. Chrome for Testing 153.0.8010.12 at `/opt/pw-browsers/chromium`
stood in for Playwright 1.57.0's pinned Chromium 143 (build 1200). Desktop
checked 1440, 820 and 360 CSS px. Pixel 7 emulation checked 412 CSS px.

The audit's retained observations, which the runner does not print, show
the same result in every project and run. The content hold returned 409, the
injected attachment returned 422, and both recorded zero calls and zero
effects. The excluded audience returned 409 `unsupported_target` with zero
invocations. The receiver recorded, per account, one call and one committed
effect for the approved revised message, and one call and zero effects for
the separate document action. The local network guard recorded zero
outside connections. The browser supplied synthetic accounts and draft
text, injected the excluded audience and the attachment field into real
requests, and substituted responses for disabled shell GETs. File-armed
flags withheld one completion, restarted the owner twice per run and, while
armed for one saved review, set the owner clock to its deadline for that
review's opted-in expiry reads.
The policy-change and payload-change cuts ran only in the native tests.

**Pending** Inspectable attachment delivery, use of real data, generalized
classification, approval and qualification for a live adapter, physical
devices, Firefox/WebKit, qualification on the pinned Chromium 143 build,
stronger Linux hostile-worker OS isolation, stronger platform isolation on
other hosts and hardware power-loss/restore. The [G3
test-message owner increment](SINGLE_DISPATCH_OWNER.md) follows this slice.
E1 mailbox adoption remains queued.
