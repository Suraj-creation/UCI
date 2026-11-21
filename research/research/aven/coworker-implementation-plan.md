# AVEN Coworker Implementation Plan

Build the first private study review on top of AVEN’s existing responsibility owner. Keep the My Agents safety release independent. The approved phone and desktop flow selects messages from one conversation, confirms one private brief, and opens the same checked result from the original conversation and Inbox → Ready.

The product decisions come from the [Coworker spec](coworker-product-and-ux-spec.md), [roadmap](recommended-capability-roadmap.md), [capability gaps](agent-capability-gap-analysis.md), and [existing behavior](../aven-coworker-implemented-capabilities.md). The prototype uses the existing AVEN mark, navigation, and chat layout. [Paper draft](https://app.paper.design/file/01M7ZAY4V9PH5CR63GDN8XJE99/p-2-1)

## 1. Shared-server My Agents safety

- [x] **Block shared-server execution.** Use the server’s auth mode as the authority in the local subagent backend, common to My Agents and chat consultation. Evaluate it before any provider code, session resume, local SDK initialization, or reuse of a local server. Suppress local install probes, catalog reads, and model sync on authenticated servers. Keep existing connection records manageable and return **Not available on a shared server**. Settings and admin role cannot enable a shared identity. Independently configured remote gateways and existing unauthenticated local deployments keep their own behavior.
- [x] **Bound local runs and prove they stop.** Consults have a 15-minute wall-clock deadline. Windows verifies Job Object and process-handle evidence, and POSIX checks the owned process group after terminating it. The same cleanup applies to timeout and cancellation. **Stop not confirmed** reports missing proof. OpenCode and MiMo now use one owned loopback server per consultation, and the DeepSeek SDK runs in an owned child. The Windows regression suite passed 143 cases, including native descendant checks.
- [x] **Keep ephemeral Codex runs fresh.** Ignore existing resume IDs when ephemeral is selected and discard any session ID emitted by the run.
- [ ] **Bind persistent sessions.** Qualify recorded host and adapter version before resuming persistent runs. Verify the settings scope with two authenticated accounts. Keep the resolved scope if observed and label it accordingly.

**Implementation seams.** `services/subagent/base.py` guards calls to local adapters, `services/subagent/models.py` guards catalog discovery, and `api/routers/subagents.py` refuses new local connections on a shared deployment. The existing chat and API paths already call the same backend. Put end-to-end regression coverage in `tests/api/test_subagents_router.py`, `tests/capabilities/test_subagent_capability.py`, and `tests/services/test_subagent_backends.py`. Start with failing tests that use a harmless stub in place of each provider operation. Run those files and `tests/services/test_subagent_long_lines.py`; run the architecture check and update the backend contracts before shipping.

## 2. Refresh the existing Coworker flow

Use the Paper Existing Coworker page to refine the current conversation entry, draft panel, tracking-only review, and exact-action detail. The current workspace and conversation name belong above the composer. Keep the owner, source, outcome, criteria, and the real action label visible during review. Use **Accept and track** when the current profile only records a responsibility. In exact-action review, show the recipient, target, effect, and approval expiry before the approve control. Keep the existing original-action receipt and access checks.

The first changes make the Coworker launcher identifiable by text, place the draft before model selection, and show the tracking-only notice before scope entry. Continue using `features/companion/CompanionConversation.tsx`, `ResponsibilityForm.tsx`, `useLifecycle.ts`, the existing Inbox decision surfaces, and their scoped draft and receipt code. Verify keyboard focus and 360 px layout, including long source names. Exercise resuming the original draft, a changed workspace, and a decision that changed or expired on another browser.

The November 21 implementation passed 123 focused backend tests, 484 frontend tests, TypeScript, and both packaged Windows browser projects using controlled accounts and a deterministic model. The desktop and Pixel 7 emulation projects passed with zero retries and zero off-platform calls. The earlier desktop workspace `401` did not recur on this run.

## 3. Admit one private review

1. **Expose a durable adult pilot entitlement.** Use `services/responsibility/config.py` and `access.py` with explicit cohort, window, retention, and account/workspace checks. Give the new workflow a fresh schema level per D-2’s conservative option. Keep existing fixtures and their schema readable. Prove that switching the pilot off fences open runs and retains unresolved accounting.
2. **Accept a scoped brief atomically.** Extend the typed envelopes in `services/responsibility/models.py` and the canonical owner/lifecycle. The browser submits an original command ID, current conversation and selected message IDs, scope revision, and criteria. Resolve messages server-side within the same conversation and workspace. Store the source revision and digest, origin, immutable `study_review_v1` execution envelope, private audience, limits, and receipt in the admission transaction. The allowed operations are reading that pinned selection, generating text and questions, and saving one private result. Creation and claim recheck entitlement and access. Accept one rejection result when selection is empty, stale, or foreign.
3. **Keep recovery tied to the original ID.** Extend `ResponsibilityOwner.get_command` and the command API with a principal-scoped unresolved projection. A saved command whose response was dropped resolves to the same record on another signed-in browser. An unsent command exists on the originating device and resends the same ID. Send no pending request text to another device or into the receipt index. Preserve idempotency for identical commands and reject conflicting reuse.

Test duplicate admissions, a stale revision, a foreign message or owner, and the saved-response and unsent cases before mounting **Prepare review**. Verify that the current tracking-only profile keeps its existing acceptance flow.

The implemented pilot uses a separately versioned study-review ledger owned by the existing responsibility owner. To authorize it, a deployment operator places `study-review-pilot.json` in the qualified local `data/system/aven/` directory. The file has version 1, an enabled flag, timezone-aware `starts_at` and `ends_at`, a retention period of 1–30 days, and explicit member entries. Each member names `account_id`, `workspace_id`, `adult_confirmed` set to true, and a granted workspace model identified by `profile_id` and `model_id`. The General workspace uses the explicit empty workspace ID. The service checks this file at admission, during execution, and before publication. The current native account and workspace checks apply to requests and background work.

## 4. Run, verify, and publish under the owner lease

| Layer | Contract and reuse | Acceptance evidence |
|---|---|---|
| Run state | Extend the owner with run, attempt and checkpoint records modeled on `u2_store.py`. Lease and fence with `leases.py`. Pin the three-attempt limit at acceptance. Checkpoint after source reading, drafting and verification. Keep the provider-capable executor outside the responsibility service to preserve its import boundary. | Killing the executor during a stage keeps completed checkpoints and runs the interrupted stage once under the replacement lease; stale holders cannot commit. |
| Execution | Enter the correct account and workspace and drive the existing turn engine with the persisted allowlist. Use exclusive tool composition and explicit source authorizations for every read. | A second source, web, memory write, learning update, external message or schedule is refused. Probe ordinary chat separately to confirm its existing tools still mount. |
| Result | Store a versioned recap, five hidden-answer questions, a worked example, source-span citations, and named criterion checks. Test structure, grounding and an independent criterion pass before publication. A ready run and the owner’s completion are distinct transitions. | The checked result is **Ready to review**. Named unmet criteria give **Partial result available**. Unsupported output fails. Owner commands enforce result revision and valid outcome. |
| Privacy and access | Use one server projection rule across result, original conversation, Inbox, search and file access. Recheck at claim, source read, publication and every protected read. Keep the pinned result with an older-version label when access survives a source edit. | Revocation after drafting seals the draft before publication. Withdrawal leaves the allowed title and notice. Revocation suppresses private details. Policy pending returns a neutral state. A previously downloaded copy remains outside AVEN’s custody. |
| Stop and usage | Reserve consumption through the existing accounting layer and settle against the usage ledger. Persist the fence independently from confirmed termination. | Cancellation reports **Stopping…** immediately and reaches **Cancelled** only after confirmed stop. Unconfirmed stop keeps usage held. A disabled pilot has the same obligation. |

Use a controlled generation fixture for replay, interruptions and refusals, then run a real permitted review before pilot release. Keep structured results under the owner’s custody. Publish status and source references, with content accessed through the checked result surface.

## 5. Return to the same result

Mount the one-conversation picker and brief in the originating Chat/Coworker flow. Show the allowed source and private audience at confirmation. Reuse the existing responsibilities Inbox and route helpers. The chat status card and Inbox → Ready use the same canonical workspace, work item, and result revision. The server decides whether either projection may include protected content. **Mark complete**, **Accept as partial**, and **Ask for changes** are versioned owner commands. Changes start a new approved revision. Markdown downloads recheck access.

Run packaged Windows and Linux browser proofs with two signed-in browser contexts, then verify on one physical phone. Cover the same result revision via both entry points, owner decisions, a changed revision, revoked access, a dropped response, and an interruption. Record latency and usage for the pilot. An open first-milestone requirement stays visible in the [pilot exit checks](coworker-product-and-ux-spec.md#13-first-implementation-slice).

The packaged Windows `study-review-browser` journey passed with a deterministic provider. The requester closed the desktop before independent verification was released. A new 360 px phone context signed in and opened the identical revision URL from both Chat and Inbox → Ready. The journey checked hidden answers, exact citation access, and a separate account's denial. It recorded zero off-platform calls. The focused backend suite passed 44 cases, including stale source/authorization, original-command replay, unconfirmed stop accounting, and expired content retirement. Five focused frontend tests, TypeScript, locale parity, and the browser contract check passed.

On November 22 the packaged Windows audit passed again with the phone context's media-device API disabled. A physical Android browser then used the same isolated fixture over Wi-Fi. After its independent native sign-in, the backend access log showed the Chat list, the first result read, the Inbox Ready list, and a second result read. Both detail requests returned HTTP 200 for the same workspace, item, and revision 1. The temporary session was removed after the check.

The separate Linux cloud task verified commit `4b0b3a7a6` on Debian 13.6 with CPython 3.12.16 and SQLite 3.53.1. Seven native POSIX tests, 30 study-review backend tests, and five UI tests passed. That packaged browser attempt stopped before launch because the overlay and tmpfs mounts failed native storage qualification. The hosted Ubuntu job stopped before runner allocation because GitHub reported an account billing or spending-limit issue. [Hosted qualification run](https://github.com/Suraj-creation/UCI/actions/runs/44936512135)

The follow-up packaged Linux audit passed at `c4252abbb` in a disposable Debian 13.7 QEMU guest. AVEN qualified writable ext4 at `/dev/vda` for `TMPDIR=/qualification/tmp`. The guest used CPython 3.12.16, SQLite 3.53.1, Node 22.23.4, and Debian Chromium through `PW_CHROMIUM_PATH`. Its standalone production build was `vRzQlD4v4ZOh5Ubpq2_xX`. Playwright reported one pass, with zero failures, skips, or flaky tests. Verification finished after the desktop closed. The separately signed-in 360 px context opened the same workspace, review ID, and revision 1 from Chat and Inbox → Ready. The audit also checked denial for a separate account.

The first ext4 guest run reached TypeScript checking before the 900-second build deadline expired under software emulation. The passing run used an 1,800-second deadline and the existing storage and browser checks. The runner now exposes that value through the optional `DEEPTUTOR_EVAL_PACKAGED_BUILD_TIMEOUT_SECONDS` setting. All 11 local integration harness tests passed.

The live check used the configured Azure OpenAI chat deployment and a synthetic conversation in an isolated AVEN home. The first draft returned message IDs in the citations arrays and failed validation. The revised prompt demonstrates the required citation object with a message ID and exact quote. Malformed replies can use the existing attempt budget and resume verification from a saved draft. The final Azure run completed both stages and recorded 472 draft and 64 verification output tokens. It reopened the same Ready revision 1 from the Chat and Inbox APIs after restarting the application container. All 32 focused source, ledger, and execution regressions passed, including bounded format recovery and refusal to publish invalid citations. [Live-provider test](../../../tests/responsibility/test_study_review_live.py)

## 6. Build on the same boundaries

- **Continue** extends the proven result route with server-owned resume targets. Store object IDs and readable anchors under the account and workspace.
- **Review offers** begin with Mastery shadow evaluation of eligibility and timing. Visible offers open the existing Mastery practice flow. Only unaided answers count toward independent learning evidence. Use a later unaided check and a holdout for pilot measurement.
- **Contextual research and formats** use the same custody, approved source scope and versioned result. Export Markdown, then qualify DOCX and PDF renders from the same revision. Condensed editions carry their own review.
- **Qualified CLI hosts** require per-user credentials, runtime isolation, job custody, revocation and stop verification. Prove one adapter first.
- **Learner, educator and institution variants** depend on D-13 through D-16 in the [product decisions](coworker-product-and-ux-spec.md#12-decisions-that-need-more-evidence).

## Deferred Paper artboards

The remaining eight artboards belong in the same Paper file. A one-time follow-up is scheduled for November 28, 2026, after the reported quota reset. Verify the name on the destination page before creating it. The local clickable prototype and screen library remain the source for these drafts.

| Page | Artboards |
|---|---|
| Foundations | Current rendered experience |
| Existing Coworker | Responsibilities overview |
| Study review 1a | Select messages · phone, Review private brief · phone, Verified result · Warm Dark |
| States | Source withdrawn · phone |
| Later concepts | Preferences and memory controls, Qualified CLI host setup |
