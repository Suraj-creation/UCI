# Keep open citations with their authorized review

Capability G11, following the [private Markdown export slice](SOURCE_EVIDENCE_EXPORT.md). This slice covers the study-review result screen on desktop, tablet and phone-sized browsers. The [programme](IMPLEMENTATION_PLAN.md) tracks the wider capability.

## User flow

A learner opens a citation and sees the exact quote with its authorized source link. If the result is withdrawn, access becomes unavailable, or the review is rechecked, the displayed quote and source action disappear with the result. When the result becomes available again, the learner chooses a citation to open. A normal background update that keeps the same authorized result visible preserves the open citation and any revealed answers.

## Architecture

The scoped read already identifies the account, workspace and requested review revision. The API checks that a successful response identifies that exact revision, and a withdrawn projection carries no result. Keep the citation selection in the component that renders the authorized result. Mount that component only while the result is available and key it to the account, workspace, review, result revision and accepted source revision. Use the selected citation ID and the current result's existing scoped route helper to build the source link.

The review page currently stores the selected quote above the authorized-result boundary. Hiding the dialog leaves that state alive, which allows the old quote to reopen after a denied read and later recovery. Keeping the selection inside the authorized component gives the dialog and its content the same lifetime. An explicit access check also hides the result until the check settles.

## Acceptance

1. Open a citation, confirm the exact text and source link, and refresh the same authorized revision in the background. The dialog stays open.
2. Withdraw or deny the source while the dialog is open. The dialog and quote disappear. Restore access without reloading the browser. The result is readable and the citation stays closed until the learner chooses it again.
3. Open a different revision. Existing citation content never attaches to the new revision's source. Check the loading state while permission is being checked.
4. Run the review component and backend source tests. Exercise the same denial, recovery and deliberate reopen in the real AVEN page on desktop, tablet and phone-sized Chromium, with isolated fixture responses. Record the scope and device limits before advancing.

## Verified scope

**✓ Done** for citations in the private study-review result. Component tests
reproduced the older quote reopening on access recovery and during an explicit
check. All 18 focused review tests passed after the fix. They cover ordinary
updates, denial, recovery and a changed revision. The source link on the new
revision retains its authorized message, branch and workspace.

The [browser audit](../../../../web/tests/e2e/review-citation-scope.audit.ts)
passed at 1440, 820 and 360 px in Chromium. It uses the real AVEN route and
isolated HTTP fixtures to exercise withdrawal and restoration without a page
reload, verify that the modal stays closed, and check the scoped source link
after reopening. Independent review and source tests were part of the 52 passing
backend checks on the merged baseline.

**✓ Done** on Linux Chromium on 2026-11-23. The host ran Ubuntu 24.04.5 LTS on
kernel 6.18.44 x86_64, CPython 3.13.18, SQLite 3.53.1, Node 22.23.5 and Chrome
for Testing 153.0.8010.12 from `/opt/pw-browsers`. With a fresh
`DEEPTUTOR_HOME`, the review source and execution suites passed 33 tests. The
browser audit ran in the `ui-audit` project against Next development mode. It
passed 3 of 3 tests at 1440, 820 and 360 px in each of two runs, with zero
retries. All API responses were the audit's isolated route fixtures. The
`ui-audit` project now honours `PW_CHROMIUM_PATH`, because this host has no
Playwright revision 1200 browser. Chrome for Testing 153.0.8010.12 stood in for
Playwright 1.57.0's pinned Chromium 143 (build 1200). Qualification on the
pinned build remains **Pending**. The audit ran against Next development mode,
not a packaged build, so packaged qualification also remains **Pending**.
Broader research and provider surfaces, Firefox and WebKit, physical devices,
OS-level isolation and power loss remain **Pending**.
