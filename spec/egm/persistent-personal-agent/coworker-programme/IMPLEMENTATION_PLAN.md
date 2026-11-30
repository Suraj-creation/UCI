# Coworker Capability Implementation Plan

**Goal** Make the 31 agreed gaps implementable and verifiable in dependency order, beginning with useful, scoped conversation search inside AVEN.

**Architecture** Keep session and work authorities where they are today. Return exact owner references to native views, gate new work under the responsibility owner, and qualify any additional connector, role, device or model before expanding access.

**Stack** Python, FastAPI, the existing scoped session stores and responsibility ledger, Next.js, React, TypeScript and native theme tokens.

**Design** [Experience and each capability](DESIGN.md) · [Shared screen system](SYSTEM.md)

## Isolation and baseline

This checkout branches off work at 3abc45bc3. Use the current worktree's paths for tests and configuration. Set a fresh test home and use an independent web install and development output. Leave tracked changes in the shared work checkout and its generated API files with their respective owners. Integrate only after comparing updated branch scopes and rerunning the overlapping tests on the intended merge base. The known active change is preparing from an exact Study Suggestion in the study-review and offer surfaces.

Start with no new storage schema, provider dependency, auth exception or migration. Reuse the existing responsive app and package boundaries. Run focused tests before and after each change. Preserve previously accepted decisions and limits, and record checked and pending scopes in the applicable feature contract.

## Progress on this branch

- **✓ Done within scope** Native Chat History shows and opens matches with their source workspace, handles a partial workspace failure, and keeps the existing management controls. Authenticated HTTP tests with two isolated SQLite accounts sharing a session ID verified account-only search, reopening the exact matched message, foreign workspace and unauthenticated denial, and private, uncacheable responses in both search modes, including empty results. Linked-surface search, ranking evaluation and a signed-in browser pilot remain pending for A4. [Session API contract](../../../backend/api-sessions.md#account-wide-conversation-search) · [History UI contract](../../../web/components-space.md#chat-history-search)
- **✓ Done within scope** B1 offline reporting and synthetic rehearsal. The report accepts approved counts and keeps shadow, visible and holdout evidence separate. [Evidence design](STUDY_SUGGESTIONS_EVIDENCE.md)
- **✓ Done within scope** B1 Offer History reopened after a deliberately delayed read in the packaged Windows desktop and phone-sized Chromium audit. A correction and Undo followed the same scoped account across browsers. [Timeout follow-up](STUDY_SUGGESTIONS_EVIDENCE.md#offer-history-timeout-follow-up)
- **Pending** B1 cohort measurement. Packaged Windows and Linux evidence is recorded. Measurement needs an approved study period and consenting participants.
- **✓ Done within scope** G11 private Markdown reviews treat quoted and generated content as literal text. The authorized download, denied reads, and desktop, tablet and phone-sized renderer checks passed. [Source evidence export](SOURCE_EVIDENCE_EXPORT.md#verified-scope)
- **✓ Done within scope** G11 private review citations close when the authorized result disappears and stay closed after access returns. The component tests and Chromium desktop, tablet and phone-width audit passed. [Citation scope](SOURCE_CITATION_SCOPE.md#verified-scope)
- **✓ Done within scope** G1 exact native test-action reviews explain a quiet-hours hold and keep the same readable review available for a refresh. Native API and Chromium desktop, tablet and phone-width checks passed. [Decision availability](ACTION_DECISION_AVAILABILITY.md#verified-scope)
- G1 saved-review expiry covers the two sealed test operations on direct Work and exact Inbox links. The negotiated read keeps the saved review inspectable and its decisions closed. [Saved review expiry](ACTION_DECISION_AVAILABILITY.md#saved-review-expiry)
- **✓ Done within scope** G4 refuses excluded destinations and explains confirmed refusals in native Slice 4 test actions. The current review and original operation records retain their separate states and exact authority. [G4 verification](#slice-05-verification)
- **✓ Done within scope** G5 shows and approves the exact native test-message payload, screens the bounded fixture text classes and refuses attachment requests. [Outbound data review](OUTBOUND_DATA_REVIEW.md#verified-scope)
- **✓ Done within scope** G3 keeps the native fake test message with its original request, dispatcher and receiver identity across replay and recovery. The linked notice opens the saved action. [Single dispatch owner](SINGLE_DISPATCH_OWNER.md#verified-scope)
- **Pending** G3 live adapter and provider operation parity, including mailbox adoption. [Remaining G3 qualification](SINGLE_DISPATCH_OWNER.md#verified-scope)
- **Pending** G5 inspectable attachment delivery, generalized screening, approval for a live adapter, and further device/platform qualification. [Remaining G5 qualification](OUTBOUND_DATA_REVIEW.md#verified-scope)
- **Pending** Broader G11 source paths, additional G1 decision reasons, and G4 qualification beyond native fake actions.
- The parallel Study Suggestions work moved forward separately in work commit 7bb9cdd57. Its review-from-offer paths and generated contracts are outside this branch's edit set.

## Slice 01 · A4 conversation search

### Task 1 · Report accurate results from available workspaces

- [x] Add an async regression to tests/services/workspace/test_navigation.py for a search request spanning 101 results. Simulate one accessible workspace returning its first 100 rows and then a temporary failure. A healthy workspace contributes one result. Require the healthy row, total 1 and an unavailable workspace entry.
- [x] Run that regression before changing the count. Today the failed workspace contributes a misleading total of 101 even though its page is dropped.
- [x] In deeptutor/services/workspace/navigation.py record the first page total per workspace, then contribute it to the aggregate only after the requested prefix has been read. Keep the existing current-workspace binding, result sort, page shape and bounded per-store reads.
- [x] Run tests/services/workspace/test_navigation.py and tests/services/session/test_history_search.py. Verify ordinary list and search metadata, literal excerpts and authorization stay within existing owners.

### Task 2 · Let the learner read and reopen a match

- [x] Extend web/tests/chat-history-search.spec.tsx with the actual history row evidence and navigation, and add a result-route test to the existing route test set. Call out distinct workspaces sharing an ID, a title match, and an existing reading destination. A native Chat message link must contain its stored numeric message ID and the actual workspace.
- [x] In web/lib/mastery-session.ts add a result route based on the existing sessionRoute. Add the message parameter only on native Chat and only for a positive JavaScript-safe numeric ID in a message match. Learning, title and other store destinations keep the base route. Use existing Chat message positioning and its removed-message recovery. Do not change ChatWorkspace.
- [x] In web/components/space/ChatHistorySection.tsx and web/components/courses/OrganizedSessionList.tsx present the current query's matches with excerpt, speaker and workspace. Keep existing active/type filters and archive behaviors, rename, delete and archive paths, visible focus, and account scoping. Pass the exact result row to opens and management where there are same-ID matches. Use a flat list during search, preserving the service sort. Keep the sidebar's existing display.
- [x] Run the frontend tests and inspect the changed History surface at desktop and 360 px. Confirm loading and empty states, long title or excerpt, warm dark, keyboard open and exact persisted chat message.

### Task 3 · Show a partial search and retry

- [x] Prove partial workspace availability survives pagination end to end. Add API client and History UI cases where one workspace is unavailable but a result from another stays visible. A Retry starts the same search. Suppress canceled results and retain exact source identity if equal IDs are returned.
- [x] In web/lib/session-api.ts expose the existing unavailable_workspaces field and merge the reported unavailable workspace IDs across pages. Keep searchAllSessions returning its existing array for callers. In History, use the scoped result plus its availability information. Show a plain message and Retry next to results.
- [x] Verify i18n parity for all bundled locales, TypeScript, lint for changed files and repo frontend/backend dependency boundaries. Keep the HTTP shape and docs synchronized. Update spec/backend/api-sessions.md, spec/web/components-space.md and the A4 status with actual checked scopes. Broader memory recall/background, unsupported exact message destinations and real ranking evidence remain visible.

### Slice 01 verification

The scoped Windows Python tests covered workspace search ordering, authoritatively
scoped results, unavailable stores, literal history text and deletion. The
focused web tests covered the API's partial availability, exact Chat destination,
existing reading destination, query cancellation and sidebar/archive regressions.
TypeScript, frontend and backend dependency checks and locale parity passed.

The browser audit used synthetic data in the actual History route. At 1280 px in
Light and 360 px in Warm Dark, separate workspaces sharing a conversation ID kept
distinct results. Both layouts showed the matching passage and partial workspace
warning, then cleared that warning after Retry. Neither layout overflowed.
Keyboard activation on desktop requested the correct native Chat message and
workspace. Broader source support and real cohort results have their own gates.

## Slice 05 · G4 native test-action refusals

1. Extend the native HTTP checks with an excluded destination and a registration change at both receiver cuts. Add section and model regressions for typed refusal copy, permitted focus targets, and original outcomes. Run the new cases against the baseline.
2. Map confirmed request receipts in the existing effect form. Project current restrictions and proven zero-call evidence through the opt-in exact detail read. Keep approval and receiver validation authoritative and retain the strict default response.
3. Run the qualified effect and occurrence tests, exercise the native Responsibilities route at three widths, and check contracts, architecture, types and focused lint. Record the scoped results and review the diff before local integration.

### Slice 05 verification

Windows 11 with qualified 64-bit CPython 3.13.15 and SQLite 3.53.1 passed
all 120 packaged `effects` cases, all 47 focused owner, HTTP and occurrence
cases, and all 17 packaged `effects-process` cases. These suites overlap. The
HTTP cases exercised an allowed action, a stored excluded-destination refusal,
an unqualified adapter and withdrawn permission. A registration change before
invocation left zero calls and zero effects. A change after the recorded call
left one call and zero effects. Replays and original outcome checks preserved
the original records without another call. The exact workspace scope also had
to match at receiver acceptance.

All 50 focused web model and section tests passed. They covered the legacy
shape, waiting for quiet hours, current permission, standing-policy refusal,
zero-call evidence and focus. Backend and frontend architecture, generated
contract checks, TypeScript, focused Ruff and ESLint, and locale parity passed.

Both packaged `effects-browser` projects passed in Chromium 143.0.7499.4 on
Windows 11. The desktop project checked 1440, 820 and 360 px, and the emulated
Pixel 7 project checked 412 px. The browser fixture changed only the synthetic
request audience for the exclusion case. The real local server returned and
saved the refusal. Both projects confirmed zero receiver calls for that action
and completed the allowed action and original-outcome recovery. The refusal
copy used the available width and its action focused the destination selector
without issuing another command. [Browser audit](../../../../web/tests/e2e/responsibility-effects.audit.ts)

On 2026-11-23 the same phases ran on Linux: Ubuntu 24.04.5 LTS, kernel
6.18.44 x86_64, CPython 3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9.
`effects` passed 154 cases and `effects-process` passed 17 cases with Linux
native process groups. `effects-browser --packaged-browser` and the default
development-mode `effects-browser` each passed both projects in two runs,
with zero skips, unexpected results, flaky cases or retries. Chrome for
Testing 153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for Playwright
1.57.0's pinned Chromium 143 (build 1200). Desktop checked 1440, 820 and
360 px and Pixel 7 emulation checked 412 px. In every project the audit's
retained observations show the injected excluded audience refused with HTTP
409 `unsupported_target` and zero receiver invocations. The allowed message
recorded one call and one effect. The fixtures were the synthetic accounts
and draft text, the injected audience and attachment fields, substituted
disabled-shell GET responses, and file-armed lost-result, restart and
review-expiry flags. The native backend, SQLite owner, preparers and fake
receiver were real. [Linux evidence](OUTBOUND_DATA_REVIEW.md#linux-2026-11-23)

**Pending** Physical device and Firefox/WebKit checks, qualification on the
pinned Chromium 143 build, stronger Linux hostile-worker OS isolation,
hardware power-loss/restore and live provider coverage. This increment uses
the qualified native fake receiver.

## Slice 06 · G5 outbound test-message review

The scoped design and acceptance matrix describe the native fake-message
policy, explicit revision, receiver cuts and exact legacy compatibility.
The Windows Chromium desktop and Pixel 7 runs exercised the same real native
routes, with fixture input injection for the absent attachment control and
the excluded audience. The linked occurrence and original receipt paths
retain their existing owners. [Design and qualification](OUTBOUND_DATA_REVIEW.md)

## Slice 08 · H4 test-message limits and usage

Exact native review shows dispatch limits before approval and ties the
post-dispatch amounts to the original test message and its evidence. The
package passed Windows Chromium desktop, tablet-sized and phone-sized
viewports plus Pixel 7 emulation. [H4 design and verification](WORK_COST.md#verification-on-windows)

## Continuing slices

G3's first increment qualifies the sealed test receiver and scoped native
entries. E1 mailbox adoption stays queued for its provider approval and
qualification. [G3 evidence](SINGLE_DISPATCH_OWNER.md#verified-scope)

The first scope in each row is the testable increment. Extend only after it passes the named acceptance. The [capability design](DESIGN.md#one-design-per-pending-capability) specifies UX, backend ownership and the end condition for each row. No capability earns an overall check by finishing the plan alone.

| Order | Capability | First owning seam and build | Depends on | Verification to require |
|---|---|---|---|---|
| 01 | A4 · Earlier conversations | Session search → workspace index → Chat History and native anchor | Current baseline | Literal excerpt, exact message, same-ID scopes, partial store warning and inaccessible destination |
| 02 | B1 · Helpful suggestions | Existing learning offers evaluator → consented measurement and holdout report | Packaged Windows and Linux passed. Consent and participant evidence required | Per-source eligibility, relevance, timing, suppression, usefulness and delayed outcome with denominators |
| 03 | G11 · Source content boundaries | ✓ Done for the closed N5 U2 source preview on the selected Work Outputs run. Scope-aware research inputs and vetted destinations remain Pending. | Existing private review and current source checks | Literal retained evidence, exact owner-scoped bytes, current withdrawal and deliberate reopen. [U2 evidence preview](U2_SOURCE_EVIDENCE.md) |
| 04 | G1 · Typed action decisions | Responsibility effect owner → disposition and exact-action preview for one operation | G11 | Changed payload, recipient, scope, expiry and account invalidate original approval |
| 05 | G4 · Hard refusals | Effect policy → registration check and final action cut | G1 | Every entry denies an excluded operation before provider credentials are used |
| 06 | G5 · Outbound data | ✓ Done for the exact fake text message and attachment denial. Pending inspectable attachments and live provider policy. | G1, G4 | Denied or opaque fields and wrong audience fail before handoff |
| 07 | G3 · Single dispatch owner | ✓ Done for native fake test messages and linked notices. Live adapter and provider operation parity Pending. | G1, G4, G5 | Same original intent and at most one receiver mutation under response loss, replay and replacement. [Evidence](SINGLE_DISPATCH_OWNER.md#verified-scope) |
| 08 | H4 · Show limits and work cost | ✓ Done for the native local test-message meter with exact accounted bytes, test units and original recovery. Live provider units, pricing and spend enforcement remain Pending. | Existing effect owner and pinned fixture binding | Concurrent claims, replay, expiry, exact original settlement, and held uncertainty. [Scoped design](WORK_COST.md) |
| 09 | G9 · Retention and removal | Done for exact private study-review custody in the adult pilot. Wider result and memory custody and coordinated writable restore remain Pending. | Owner record lifetime policy | The exact review distinguishes confirmed source withdrawal, expiry awaiting cleanup and removal from the active review store. Broader G9 must prove that revoked data remains absent after rebuild and writable restore, and that allowed audit and receipts survive. [Native contract](../../../backend/api-responsibilities.md#private-study-review-pilot) |
| 10 | B5 · Background research | Responsibility owner → one scoped native research workload and result read | G11, H4, G9 | Browser/executor interruption and resumed checkpoint, verified stop and revocation |
| 11 | B6 · Durable plan | Planner handoff → ordered accepted assignments and dependency status | B5 | Failure, cycle, retry, scope revision and partial outcome with no duplicate completed step |
| 12 | B7 · Verified closure | Checked result and criteria → owner closure → exact revision exports | B5, B6, G9 | Same numbers/citations across Markdown and approved office formats; rejected unknown action |
| 13 | A7 · Standing intents | Existing occurrence owner → versioned preview and bounded grant | B5, H4, G9 | Trial, local-time slot/restart, quiet/grace, consent removal and cap |
| 14 | E5 · Verified event ingress | Scoped provider adapter → native occurrence admission | A7, G11, G4 | Verified event id/signature, replay, expiry, revocation and causal receipt |
| 15 | B2 · Live change monitoring | Authorized source reader/ingress → source epoch and saved cursor | E5, A7 | Stable dedupe and lag, bounded catch-up, no fetch after source revocation |
| 16 | B8 · Adaptive follow-up | Occurrence and Inbox owners → bounded wait and separate notices | A7, B2, B7 | Two decisions, separate acknowledgment, restart, quiet timing and stop |
| 17 | G10 · Tenant governance | Native account/workspace policy → reviewed educator/institution entitlements | Owner policy approval, G9 | Independent grant revocation, offboarding, audit/export and restore |
| 18 | A1 · Shared personal identity | Existing profile and Partner bindings → one stable account profile | G10 | Same scoped identity after rename/restart; unlink one channel only |
| 19 | A2 · Linked return | Continue/receipt owner → first scoped linked surface and actual handset | A1 and exact device/transport qualification | Same work and message revision, expired link denial, original command replay |
| 20 | C3 · Specialist principal | Worker registration and permission source under one tenant | G10, G11, H4 | Rotation, offboarding, no cross-tenant use, checked evidence returned |
| 21 | C2 · Children and coordination | Native planner and assignment owner → dependents and scoped stops | B6, B7, C3 | Two children with conflict, one stop, stale result and aggregate accounting |
| 22 | E1 · One mailbox | Qualified OAuth and effect operation → read/draft then sandbox send | G1, G3–G5, G11, provider sandbox approval | Revocation, recipient change, original provider lookup, no blind resend |
| 23 | E2 · One calendar | Scoped read → conditionally versioned create/update with invite effect | G1, G3–G5 and named provider | Timezone, version conflict, collision, revocation and original receipt |
| 24 | F3 · Collaboration | Co-writer owner → conditional block/document versions and attribution | Policy and retention when shared | Two edits on one base, visible conflict, revocation, revision restore |
| 25 | A5 · Reviewed skills | Existing skill catalog → new reviewed revision pinned to one working example | B6, B7, A7, G11 | Review/approval, replay, tool denied on revoked scope, rollback |
| 26 | G6 · Host network boundaries | Runtime policy → approved origin and independent host enforcement | G4, G11, controlled host | Isolation, resource reachability and redirect checks with inert endpoints |
| 27 | D3 · Isolated execution | Computer owner, sandbox and supervisor → one pinned host/image | G6, H4, selected host approval | Resource, display, file, runtime and whole-process stop proof |
| 28 | D5 · Private sign-in | Host session/credential broker with private owner custody | D3, G9, approved sandbox account | Secrets absent from all agent-visible outputs; separate token and remote session revocation |
| 29 | D1 · Hosted browser | Computer owner → persistent exact browser profile and handback | D3, D5, G6 | Same profile on replacement, no input during owner hold, foreign-access refusal |
| 30 | D4 · Paired device | Local subagent guard and per-user adapter → per-job device grant | D3, D5, G6, approved host | Revoked/right account, offline and stop-confirmed cases with no host substitution |
| 31 | E6 · Live voice | Voice API and native turn owner → bounded call and transcript projection | Device permission and retention proof | Latency, barge-in, mobile mic denial, audio stop and durable turn recovery |

## Slice 02 · Collect actual Study Suggestions evidence

The [reporting design](STUDY_SUGGESTIONS_EVIDENCE.md) defines the aggregate input, phase boundaries, denominators and acceptance checks. The first implementation is an offline report and synthetic rehearsal. An actual learner sample and pilot decision remain **Pending**.

1. Start with the [existing offer metrics](../../../../research/research/aven/coworker-product-and-ux-spec.md#57-measuring-usefulness). Approve the observation period and the minimum usable denominators with the pilot owner before starting. Freeze the phase, source eligibility, revision and holdout assignment for that window.
2. In shadow mode, sampled checks include eligible, suppressed and missed signals. Retain an opaque sample ID, source kind, check time, eligible/quiet state and suppression reason. An authorized reviewer labels relevance and timing. Summaries use counts and time windows. Leave raw material, answer text, private excerpts, names and message IDs in their original store.
3. In visible mode, use separately consented members and a stable holdout. Keep shown, opened, dismissed, source stopped and inferred correction distinct. Count meaningful completion using the existing spec definition. Keep both denominators and withdrawals. Assess later unaided recall against holdout eligibility at the same objective window. Assisted attempts never count as unaided.
4. Publish sample size and missing coverage per source, exposure and observation window. Report the existing 50% meaningful-completion, 20% dismissal and 10% false-interruption benchmarks where those measures are available. Report missed opportunity and time to return without inventing success targets. Shadow results describe timing and eligibility. Cohort outcomes determine the wider pilot gate.
5. The checkout already has the packaged Windows and Linux proof. This phase requires real opted-in use. A synthetic rehearsal can check reporting and state separation. Real learner outcome and approval remain **Pending** until evidenced.

## Evidence and release

Run the package's focused contract/API/service/UI checks for each shipped slice. Measure only agreed pilot data, without raw transcripts in telemetry. Validate desktop, phone-sized, Light/Warm Dark and keyboard states. Distinguish physical device, live provider, true host and cohort evidence from automated fixtures. Before widening authorization, record approved policy, actual supported dependencies, verified rollout and rollback cuts, and what remains pending.
