# AVEN Coworker and Personal Agent implementation status

Implementation baseline `09436286f1771bd68e543ee370abc93a68ea9117` on `work`, checked November 23, 2026. This is the delivery status index. The linked designs and acceptance cases define the intended behavior. Pending includes remaining implementation, qualification, and owner decisions.

## November 25 interface update

Coworker identifies the shared Chat. Responsibilities gives scope, activity, outputs and evaluation tools distinct views, with exact approval and recovery links. When a status decision goes stale, the updated flow lets the owner load the current version and decide again. The capability and rollout gaps are listed below.

[Current product walkthrough](../../../spec/egm/persistent-personal-agent/implementation/coworker_personal_agent_product_state_2026-11-25.md) · [Updated browser contract](../../../spec/web/features-responsibilities.md#coworker-and-responsibilities-experience-2026-11-25) · [Linux baseline audit](../../../spec/egm/persistent-personal-agent/implementation/coworker_personal_agent_claims_audit_2026-11-24.md)

## Verified delivery

The [December 2 integration checks](../../../spec/egm/personal-learning-agent/implementation/WORK_MERGE_QUALIFICATION_2026-12-02.md)
record the `work` and `main` revisions, local test coverage and release qualifications.

**November 30 · S3.1 synthetic guardian permission.** A verified guardian can
propose a private due-Practice check, narrow its end time and revoke it. The
learner can decline, accept, pause, resume, stop and reopen a pinned result.
The guardian sees the last check time. Only the learner sees the item.
The owner selected synthetic G4 policy only. Real learner rollout is pending.
[Scope, commands and packaged browser proof](../../../spec/egm/personal-learning-agent/implementation/S3_1_GUARDIAN_PRACTICE.md)

**December 1 · AVEN S3.1–S6.3 local delivery.** The local implementation
adds the classroom worksheet, the managed brief and file proposal, the course
feed and calendar sandbox, the sealed browser handback, the desktop control
simulation, and the paired notes copy. The delivery record names each ordinary
entry point and its qualification scope. [Local delivery and qualification](../../../spec/egm/personal-learning-agent/implementation/S3_TO_S6_LOCAL_DELIVERY.md)

| Scope | Evidence |
| --- | --- |
| Native Coworker chat, voice input and playback, and responsibility drafts | [Coworker walkthrough](../aven-coworker-implemented-capabilities.md) |
| Scoped Work controls, Inbox items and original receipts, planner handoff, accounting, sealed effects, U2, routines, reviewed memory, and computer takeover | [Personal Agent programme ledger](../../../spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md) |
| Native Chat History search and account/workspace isolation | [A4 programme progress](../../../spec/egm/persistent-personal-agent/coworker-programme/IMPLEMENTATION_PLAN.md#progress-on-this-branch) |
| Continue for browser chat and private review. The private study-review return has a separate Android check. | [Continue and study-review evidence](coworker-implementation-plan.md) |
| The adult two-signal Study Suggestions pilot, prepare-for-later, and exact guided practice with a later private check | [Study Suggestions and guided-review evidence](coworker-implementation-plan.md#step-2c--guided-review-and-later-check) |
| G1 quiet-hours and saved exact review expiry, G3 single dispatch owner, G4 hard refusals, G5 outbound text review, and H4 work-cost preview for the sealed test scope | [Action decisions](../../../spec/egm/persistent-personal-agent/coworker-programme/ACTION_DECISION_AVAILABILITY.md) · [Dispatch](../../../spec/egm/persistent-personal-agent/coworker-programme/SINGLE_DISPATCH_OWNER.md) · [Outbound review](../../../spec/egm/persistent-personal-agent/coworker-programme/OUTBOUND_DATA_REVIEW.md) · [Work cost](../../../spec/egm/persistent-personal-agent/coworker-programme/WORK_COST.md) |
| G9 private study-review custody and response-time access checks, including guided review on the publication merge | [Native study-review contract](../../../spec/backend/api-responsibilities.md#private-study-review-pilot) · [Publication merge](https://github.com/Suraj-creation/UCI/commit/09436286f1771bd68e543ee370abc93a68ea9117) |
| G11 literal private-review citations and Markdown, plus retained U2 source preview on the selected Work output | [U2 source evidence](../../../spec/egm/persistent-personal-agent/coworker-programme/U2_SOURCE_EVIDENCE.md) |
| A4 signed-in Chat History search on the real local server: two accounts, same-ID workspaces, literal excerpts, exact message open by click and keyboard, outsider and signed-out denial, archived and deleted outcomes, and injected partial-workspace Retry at 1280 and 360 px. Reviewed `d2387991a`, November 23, 2026. | [History search contract](../../../spec/web/components-space.md#chat-history-search) · [Audit](../../../web/tests/e2e/history-search.audit.ts) |
| A4 exact archived actions for same-ID conversations: Chat History and Settings archive open, Unarchive, delete and Delete all use the clicked row's workspace, with per-row busy state, and tutor threads are matched in their own workspace. Reviewed `67e0e3845`, November 23, 2026. | [History search contract](../../../spec/web/components-space.md#chat-history-search) |
| Shared-server My Agents safeguards and bounded local stop in the permitted configuration | [My Agents evidence](coworker-implementation-plan.md#1-shared-server-my-agents-safety) |

## Pending capability scope

Each row describes the remaining work for that capability. The [implementation programme](../../../spec/egm/persistent-personal-agent/coworker-programme/IMPLEMENTATION_PLAN.md#continuing-slices) supplies delivery order and dependencies. See also the [capability inventory](existing-capability-inventory.md) and [gap register](agent-capability-gap-analysis.md#46-build-status-by-gap).

| ID | Capability | State | What remains |
| --- | --- | --- | --- |
| A1 | Shared Coworker identity | Pending | One durable identity across web, messaging, and paired devices, with independent unlinking. |
| A2 | Exact return across surfaces | Pending | Physical handset Continue, additional work types, and a linked client with revocable access and original receipts. |
| A3 | Personal profile recall | Pending | Verify scoped preferences and fact recall, provenance, limits, and erasure across linked surfaces. |
| A4 | Earlier conversations | Pending | Ranking evaluation, scoped linked-surface search with exact links and revocation, physical-device coverage, and the real store failure in the browser on Windows and other engines (Linux Chromium recorded below). Windows History audit results for Chromium, Firefox and WebKit are recorded below. |
| A5 | Reviewed skills | Pending | Promote a proven workflow to a versioned skill with preview, approval, replay, retirement, and rollback. |
| A6 | Governed memory | Pending | Cross-store correction, withdrawal, deletion, copies, backups, and restore. |
| A7 | Standing requests | Pending | Inspectable versioned instructions, bounded grant and budget, local cadence, trial run, and removal of consent. |
| B1 | Study Suggestions | Pending | Consented shadow and holdout measurement, usefulness and unaided recall, and more qualified signals. The Offer History Linux replay with the alternate browser and the Windows packaged Chromium 143 replay are recorded. The Linux run on the pinned build remains pending. |
| B2 | Live change monitoring | Pending | One authorized external source with a saved cursor, deduplication, bounded catch-up, and revocation. |
| B3 | Schedule and wake | Pending | Real-clock occurrence through timezone, quiet hours, grace, restart, host replacement, and explained skips. |
| B4 | General responsibility execution | Pending | Additional owner-authorized work types with versioned execution scope, status, controls, and receipts. |
| B5 | Background and contextual research | Pending | An accepted brief on authorized sources, block checkpoints, conflicting or missing evidence, work questions, recovery, and verified stop. A fixture-backed research connection candidate (one learner-approved arXiv abstract connection from all four home modes, with exact return) awaits independent review. A live source, owner data approval and broader research remain open. [Candidate record](../../../spec/egm/personal-learning-agent/implementation/RESEARCH_CONNECTION_CANDIDATE_2026-12-03.md) |
| B6 | Durable plans | Pending | Accepted ordered assignments, dependency and cycle handling, scoped retry, revision, and partial outcomes. |
| B7 | Verified closure | Pending | Owner acceptance and criteria across broader work, with evidence retained through revision and reopening. |
| B8 | Adaptive follow-up | Pending | Bounded waiting, backoff, quiet timing, and independent decision notices and acknowledgments. |
| C1 | Bounded delegation | Pending | A real child receives scoped sources and actions, a budget, checked evidence, and independent stop. |
| C2 | Specialist coordination | Pending | Multi-child dependencies, conflicts, independent cancellation, stale-result fencing, and aggregate accounting. |
| C3 | Specialist identity | Pending | Tenant-scoped identities and credentials, rotation, and verified offboarding. |
| D1 | Hosted browser | Pending | Qualified live navigation, persistent authorized profile, exact resume, takeover, and handback. |
| D2 | Human takeover | Pending | General display, return of control, verified stop, and host-loss evidence. |
| D3 | Isolated execution | Pending | Dedicated host and pinned image with isolated display and terminal, quotas, egress, and whole-process cleanup. |
| D4 | Paired device and CLI | Pending | One qualified per-user host and adapter with identity-bound resume, artifact handoff, offline behavior, revocation, and stop. |
| D5 | Private sign-in | Pending | Model-blind sign-in and separate grant, credential, cookie, and remote session revocation. |
| D6 | Sandbox qualification | Pending | Runtime-specific isolation, file scope, artifact capture, limits, and cleanup proof. |
| E1 | Mailbox | Pending | Approved provider read and draft, verified-sender intake, exact recipient and payload approval, sandbox send, and original receipt recovery. |
| E2 | Calendar | Pending | Scoped reads and versioned updates with timezone, collision, invite, revocation, and receipt evidence. |
| E3 | Linked channels and delivery | Pending | Scoped channel read/control, opted-in self-delivery, delivery receipts, and exact reviewed human-help packets. |
| E4 | Connector grants | Pending | Responsibility-bound subject, allowed actions, audience, expiry, revocation, and receipt. |
| E5 | Verified event intake | Pending | Signed subscriptions with source epochs, replay, expiry, revocation, and event-to-work receipts. |
| E6 | Live voice | Pending | Call interruption, microphone permissions, audio stop, transcript custody, and continuation of the same work. |
| E7 | Multimodal work | Pending | Qualified providers, models, and file types for an end-to-end responsibility. |
| F1 | Canonical results and formats | Pending | Typed claims and values, matching PDF and DOCX, reviewed PPTX editions, independent render retry, anchored questions, and source-change impact. |
| F2 | Workspace and artifact custody | Pending | Coordinated recovery and retention across files, notebooks, knowledge bases, and responsibility outputs. |
| F3 | Shared co-writing | Pending | Attribution, conditional revisions, visible conflicts, revision restore, and revocation. |
| F4 | External knowledge sources | Pending | Source access and revision changes propagate to derived knowledge and artifacts. |
| G1 | Typed action decisions | Pending | Additional reasons and real registered operations beyond the shipped quiet-hours and expiry cases. |
| G2 | Exact approval across surfaces | Pending | A real provider and linked surface enforce exact payload, account, recipient, and revision. |
| G3 | Single dispatch owner | Pending | One live operation across all eligible entry points with provider idempotency and original-only uncertainty recovery. |
| G4 | Hard refusals | Pending | Consistent refusal and versioned source, tool, action, audience, and limit checks across real adapters. |
| G5 | Outbound data review | Pending | Inspectable attachments, broader classification and redaction, and a real provider policy. |
| G6 | Network limits | Pending | Independently enforced allowed destinations and redirects for hosted and paired runtimes. |
| G7 | Accountability | Pending | Event, actor, grant, approval, dispatch, and receipt correlation, plus tenant audit export. |
| G8 | Stop across boundaries | Pending | Scoped stop for children, schedules, linked channels, and real external effects while preserving uncertain outcomes. |
| G9 | Retention, deletion, and restore | Pending | Other result and memory custody, production lifetimes, export/reset, cross-store deletion, and writable coordinated restore. |
| G10 | Learner and tenant governance | Pending | Learner, guardian, educator, and institution authority, templates, cohort policy, offboarding, audit, and revocation. |
| G11 | Source evidence and withdrawal | Pending | Live and broader research source qualification plus withdrawal across search, caches, renderers, and outputs. Linux browser runs of the shipped citation scope and U2 evidence are recorded. Still pending: pinned Chromium 143 build, packaged-build citation audit, OS isolation, power loss, Firefox/WebKit, and physical devices. |
| H1 | Recovery | Pending | General worker takeover, host loss, uncertain real effects, and coordinated writable restore fencing stale workers. |
| H2 | Operations | Pending | Provider-receipt correlation, progress monitoring, alerts, incident drills, supported rollout, and rollback. |
| H3 | Evaluation | Pending | Labelled interruption and long-chain checks, real provider and host-loss replays, and reproducible workload comparisons. |
| H4 | Real cost and limits | Pending | Real tokens, time, compute, pricing, and spend at run, parent, and payer scope, including uncertain usage settlement. |

## Additional drafted work and release gates

- **Learning experiences.** Expand to recurring mistakes, interrupted sessions, revised reading, explanation formats, and exam or study plans. Add goal and preference confirmation, a daily brief, planning for available time, and objective-based teach-back with later unaided evidence. [Learning roadmap](recommended-capability-roadmap.md#milestone-2--proactive-adaptive-learning-help)
- **Adult study-review pilot.** Complete packaged lost-response versus never-sent recovery, packaged stop confirmation and held usage, and actual cohort latency and cost measurements. [Pilot exit checks](coworker-product-and-ux-spec.md#13-first-implementation-slice)
- **Owner decisions.** Retain open choices on migration and restore, unsent draft sync, signal overlap and pilot targets, class and exam dates, cohort authority, institution download and membership policies, self-delivery, execution host and adapter scope, and multi-source run scope. [UX decisions](coworker-product-and-ux-spec.md#12-decisions-that-need-more-evidence)
- **Production acceptance.** The whole Personal Agent A–G scenarios remain open even where individual tests have passed. Also track coordinated backup, writable restore, release monitoring and rollback, physical devices, and runtime isolation qualification. [Acceptance plan](../../../spec/egm/persistent-personal-agent/acceptance_plan.md) · [Production gap audit](../../../spec/egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md)
- **Design backlog.** Eight deferred Paper artboards are recorded in the [Coworker implementation plan](coworker-implementation-plan.md#deferred-paper-artboards).

## Updating delivery status

Update the relevant row and add a brief dated receipt after an independently verified delivery. Record the exact scope, reviewed commit, checks, platforms, and remaining qualification. Use `Done` only when the scope named in that row is implemented, reviewed, and published. An implemented sub-slice can have a delivery receipt while its wider capability remains Pending.

### Delivery receipts

- **2026-11-23 · A4 signed-in browser proof.** Base `8ec19657e`, reviewed candidate `d2387991a20f8e7a5eeea72054c9588c93653602` (independent review: Approved). Linux cloud host, Chromium build 1243 via `/opt/pw-browsers/chromium`. The `history-search-browser` phase passed on `history-search-desktop` (1280 px) and `history-search-mobile` (Pixel 7 at 360 px) in three runs, with zero flaky, zero outbound attempts and zero model turns. Also passed: 14 session and workspace pytest cases, the architecture check, typecheck, `contracts:check`, ESLint and the History vitest specs. The partial-workspace warning was fixture-injected. The audit shows the Unarchive control but does not exercise restore. No product code changed.
- **2026-11-23 · A4 real partial-workspace search in the browser.** Base `1355b6801`, reviewed candidate `10a244023197fbc004f2265d3159ec8a903d6f9c` (independent review: Approved). Linux 6.18 x86_64 cloud host, CPython 3.13.18, SQLite 3.53.1, Node 22.23.5, Playwright 1.57.0, Chrome for Testing 153.0.8010.12 (build 1243) standing in for the pinned Chromium. The fixture-injected partial reply was replaced with a genuine store read failure. The audit moves the second synthetic workspace's `chat_history.db` aside inside the owned evaluation home, leaving an empty directory at its path, so the server's SQLite open fails. The backend log records the `OperationalError`. The other workspace's exact row, workspace provenance and exact-message open stayed usable. After restore, Retry returned both rows with no unavailable workspace, through both the UI and the API. `history-search-browser` passed on desktop (1280 px) and Pixel 7 (360 px), three runs by the implementer and two by the reviewer. All runs had zero unexpected, zero flaky and zero outbound results. Also passed: 17 session and workspace pytest cases, including a new unopenable-store case; the architecture check; typecheck; `contracts:check`; and ESLint. No product code or ranking changed. Windows, Firefox, WebKit, PocketBase stores and physical devices were not run for this case.
- **2026-11-23 · A4 exact archived same-ID actions.** Base `d6899195e`, reviewed candidate `67e0e38451ba56ffcfc6c622a26d4aced3686c58` (independent review: Approved). Fixed a defect where archived open, restore and delete resolved the workspace by session ID alone. The three new vitest cases failed at the base and pass on the candidate. History specs passed 16/16. `test:node` had 1620 passes with the same 3 unrelated failures as the base (#51, #161, #372). Also passed: typecheck, `contracts:check`, ESLint, the architecture check, and 14 pytest cases. `history-search-browser` passed on desktop and Pixel 7 at 360 px in three runs. The audit restored the second-listed twin and confirmed through the UI and API that the other stayed archived.
- **2026-11-23 · G11 Linux qualification of shipped citation scope and U2 source evidence.** Base `faef3a716`. Reviewed candidate `fc327ac1ddf012431c210c913a3b87257b9f2c7c` (first review: Changes Required for doc overstatements; re-review: Approved). Host: Ubuntu 24.04.5, CPython 3.13.18, SQLite 3.53.1, Chrome for Testing 153 standing in for the pinned Chromium 143.
  - Citation-scope audit: 3/3 at 1440, 820 and 360 px against Next dev with isolated fixtures, reproduced by review.
  - `u2-browser`: 2/2 projects, 0 flaky, 0 outbound, reproduced by review.
  - `n7-browser`: 2/2.
  - Backend: 33 study-review cases and 41 U2/N7 cases. One historical OpenAPI count comparator was deselected; it fails identically at base, as on Windows.
  - The export renderer check was a one-time manual run and cannot be reproduced from the repository.
  - The only non-doc change: `ui-audit` honours `PW_CHROMIUM_PATH`.
- **2026-11-23 · Linux qualification of sealed native test-action effects (G1, G4, G5, G3, H4).** Base `61bfc387f`. Reviewed candidate `a21ed93ba970a00eb03267c2d4dc9475cdac21a3`. The first review returned Changes Required on unreconciled counts and unsourced settlement figures; the re-review Approved it. The candidate changes docs only. Host: Ubuntu 24.04.5, Chrome for Testing 153 standing in for the pinned Chromium 143.
  - Reproduced by review: `effects` 154 passed, `effects-browser --packaged-browser` 2/2 (1440, 820 and 360 px, plus Pixel 7), and the settlement tests 10/10.
  - Recorded by the implementer: `effects-process` 17, `accounting` 45, `n6-browser` 2/2 twice, and the G1 quiet-hours audit 3/3 against Next dev.
  - `accounting-browser` fails at base, because its request allowlist predates the study-review availability read added in 4ce974e. This is queued as the next fix.
  - Pending: the pinned build, a packaged G1 audit, OS isolation, power loss, Firefox/WebKit, devices, live providers, and the Slice 1 Linux phases.
- **2026-11-23 · Browser audit request guards restored (H4 accounting, planning handoff, lifecycle).**
  - Base `5fa704e25`, reviewed candidate `6e4b3ec1440c6e922fecd8cd5428e0dc8ca1816d` (independent review: Approved).
  - Change: the shared sidebar's first-party `GET /api/study-reviews/availability` is added as an exact-path GET shell stub (disabled state). The guards are otherwise unchanged.
  - Results on Linux with Chrome for Testing 153, reproduced by review:
    - `accounting-browser`: 2/2, Next dev mode.
    - `browser` (lifecycle): 2/2.
    - `handoff-desktop`: passes.
  - Still failing: `handoff-mobile` times out before its guard. The `View Plan a study week · mobile` link is not found at 412 px. The implementer reports this also failed at base; resolved in the next receipt.
- **2026-11-23 · Planning handoff phone journey restored.**
  - Base `4902412a9`, reviewed candidate `6f96f0bc27d100ce5b4a146251a9ff596c0a60bd` (independent review: Approved).
  - Cause: a stale audit locator, not a product defect. Commit `1699e29` deliberately hides the responsibilities list below 1024 px while a record is open and adds the "All responsibilities" return.
  - Change: on narrow screens the audit now takes that return and checks the exact row, ID, waiting state, workspace and version at all five checkpoints. Desktop keeps the in-place check, which is now exact-name and ID-bound. No product code changed.
  - Checks:
    - `handoff-browser`: both projects passed (two implementer runs, one reproduced by review).
    - `responsibilities-page` specs: 39/39.
    - Typecheck and ESLint clean.
    - Chrome for Testing 153 stood in for the pinned Chromium 143.
- **2026-11-23 · B1 Offer History Linux replay, Slice 1 Linux runner phases, and the effect-detail correction.**
  - Base `261a6575`. Reviewed candidate `a8da56ee591932520a96b54ebf3e9214d2e07f3e`. The independent review approved the code and found the docs accurate. It first returned Clarification Required until its own reruns finished.
  - Fixed a cross-platform defect from `7afb9c4`. Exact effect-detail reads that sent `include_review_expiry` to a tracking-only store returned 503 instead of 404 `effects_unsupported`. `SQLiteLedger.effect_detail` now accepts that flag positionally, with regression coverage. The base failure was reproduced by review.
  - Linux, reproduced by review:
    - `http`: 43
    - `effects`: 154
    - `storage`: 172
    - `contracts`: passed
    - `learning-offers-browser`: 1/1 with the 9 s delayed phone read, correction and Undo
  - Reported by the implementer: `model` 125, and two further browser runs.
  - Chrome for Testing 153 stood in for the pinned Chromium 143. Cohort evidence for B1 remains blocked on consent.
- **2026-11-23 · Linux replay of the remaining browser journeys and Coworker phone layout fix.** Base `fc1445863`, reviewed candidate `235420244de22bb4b93dad5c1bc73a2eb82132de` (independent review: Approved).
  - Linux results from the implementer:
    - `continuity-browser`: 1/1 twice. This ran in development mode only; the runner has no packaged mode for it.
    - `study-review-browser`: packaged, 1/1 in three runs.
    - `offer-review-browser`: packaged, 1/1 twice.
    - `companion-browser`: packaged, 2/2 twice after the fixes below. Review reproduced one pass; one earlier review run under concurrent load failed on two shell-read 401s, which is unexplained and may be a timing flake.
  - Fixes:
    - A product defect: German draft buttons overflowed the Coworker dialog at 206 px. They now wrap, with a vitest regression that fails at base.
    - The companion audit was updated after the 43c5ead "Keep my place" status and the newer shell reads, which now answer an explicit 404. No assertion was weakened.
  - Blocked: computer takeover (n8) on Linux. It needs the KVM guest qualification on an approved host. The runner now reports NOT RUN, exit 2.
  - Chrome for Testing 153 stood in for the pinned Chromium 143.

- **2026-11-23 · Windows pinned-browser and AppContainer follow-up.** Baseline `656d6d4b8369eea95adf24d3953a9ca4345b1e14`. Windows 11 x64 build 26200, CPython 3.13.15, SQLite 3.53.1, Node 24.14.1, Playwright 1.57.0 and its pinned browsers. One verified Next standalone artifact (`yXgtKzAztAw0-Vn5U1HID`) was replayed with matched frontend inputs and a fixed dependency checkout. Each phase used a fresh synthetic home.
  - **Chromium 143.0.7499.4 (build 1200), packaged Next:** Continue 1/1, History search 2/2, private study review 1/1, offer review 1/1, Study Suggestions 1/1, and Coworker 2/2 after the audit correction. The Continue phase now accepts `--packaged-browser` and exercises the same native restart journey on the standalone build.
  - **Coworker audit:** Before correction, desktop failed on credential-free shell reads after successful logout and before the next successful login. The backend access log showed five 401 responses in those intervals across the two projects. The audit now records request-time provenance and accepts only the two scoped GET denials on the primary page in that acknowledged logout window, with no credential and the native Bearer challenge. Each corrected project also proved both exact native denial responses directly. The two corrected packaged projects passed with zero unexpected or flaky results. The earlier Linux run did not retain the equivalent request trace.
  - **History search:** Firefox 144.0.2 (1497) and WebKit 26.0 (2227) each passed two packaged projects at 1280 and 360 CSS px on Windows. The alternate-engine profiles used the same audit and viewport sizes. The partial-workspace response in this audit is fixture-injected. Actual workspace store failure, ranking and physical-device qualification remain open.
  - **Windows AppContainer:** `n8-native` 41/41 and `n8-browser` 2/2 (development frontend), with the sealed worksheet and the pinned Chromium image. Linux KVM qualification and physical-device evidence remain open.
  - **Study Suggestions reporter:** 15/15 offline tests passed. Participant consent and approved real aggregate data remain required.
