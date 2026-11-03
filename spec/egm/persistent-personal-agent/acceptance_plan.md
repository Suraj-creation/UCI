# Current local A-G acceptance plan

Date: 2026-11-03. Newly authored prerequisites and assertions based on the handoff's A-G capability index. These are not recovered original assertions. All scenarios are **specified, not executed**. A documentation check does not change that state.

## Common prerequisites and evidence

Use a disposable configured host, a store whose transaction/claim behavior is under test, synthetic non-admin users Alice and Bob in separate workspaces, finite limits, pinned adapters, deterministic clock/failure controls and observable fake providers for effects. No private accounts, paid enrollment, real outbound messages or production outage is needed for the controlled fixture. Scenario C additionally needs a real isolated computer and controlled test site; a fake screenshot cannot pass it. Later live provider/channel qualification has its own account/grant and spend configuration.

Each run records case/configuration version, source commit, host/store/backend versions, user/scope, parent/assignment/attempt/action/artifact/delivery correlations, event/checkpoint sequence, effect counts, usage/reservations, actual assertions and exceptions. Retain redacted raw receipts and output versions. Denied access logs must avoid leaking another user's content or revealing object existence. Exported evidence must itself obey owner/audience scope.

| Scenario | Purpose | Failure means |
| --- | --- | --- |
| A | Useful specialist research and verified artifacts | A task marked done without supported, readable outputs |
| B | Responsibility survives interruption safely | Duplicate/lost work, erased attempts or blind effect retry |
| C | Qualified isolated computer/browser/files with takeover | A shell or mocked browser is presented as full computer capability |
| D | Exact-action approval and audit | A stale, replayed or wrongly scoped decision authorizes an effect |
| E | Deduplicated proactive work and attention | A schedule causes duplicate work, runaway retries or notifications |
| F | Non-admin cross-user denial | Isolation depends on administrator-only behavior |
| G | One responsibility across authenticated interfaces | Each surface starts its own conflicting outcome authority |

## A: research and verified delivery

Prerequisites: [U2 configuration](u2_workload_decision.md), exactly three resource identities, scoped evidence fixtures and four proposed output formats. Steps: admit once; run two bounded tracks; synthesize; run a separate challenge; publish versions; deliver through an authenticated fixture audience. Assert LOCAL-W01 through LOCAL-W05 and LOCAL-W12 through LOCAL-W20, including every decisive claim's evidence, disclosed assumptions, plan feasibility, digest integrity, parsability and owner readability. Tamper with an artifact and remove one decisive source to ensure verification fails or the outcome becomes explicit partial/blocked. Successful tool calls and existing files are insufficient.

Evidence: admission receipt, per-assignment attempts/usage, claim-to-source challenge record, output versions, mechanical findings, substantive objections and delivery receipt. Human acceptance stays unrecorded until an actual owner decision on that version.

## B: interruption and unknown effects

Prerequisites: deterministic fake effect provider with an observable call ledger and optional idempotency/lookup modes, two workers and controlled crash points. Steps: checkpoint track 1; interrupt track 2; restart under new authority; inspect old/new attempts; attempt a stale checkpoint. Repeat before dispatch, after dispatch with lost reply, after reply before checkpoint and after artifact publication before notification. Repeat with lookup unavailable, expired idempotency retention, revoked grants, cancellation and exhausted budget.

Assert LOCAL-W06 through LOCAL-W12: same parent, preserved completed evidence, retained failures, bounded replacements, stale-owner rejection and no blind repeat of an unknown effect. For the one-write/lost-reply case, assert exactly one provider effect when lookup or qualified idempotency resolves it. Where it cannot be resolved, assert no automatic second send and a visible pending decision. Never call that case successful delivery merely because it avoided duplication.

Evidence: crash-point log, parent/attempt history, before/after evidence digests, fencing rejection, intent/reconciliation receipts, external call counts and aggregate usage. Fake-provider success establishes orchestration behavior only, not a live provider guarantee.

## C: actual isolated computer and human control

Prerequisites: a real qualified isolated browser/desktop with terminal and file interfaces, scoped credentials or no credentials, two tenant fixtures, declared network/filesystem limits and a controlled site requiring interaction. Use a local controlled website to fill a form, save a generated file, inspect it in the terminal and export it through scoped artifacts. Persist the profile/workspace across one declared restart boundary. Give the human control during a queued agent action; release it and require a fresh snapshot before further agent input.

Assert browser interaction changes the controlled site's state; exported bytes match; allowed profile/workspace state persists at the promised boundary; Bob cannot inspect Alice's computer/profile/files; a forbidden path/network target is denied by the execution boundary; revocation prevents further agent input; takeover blocks stale actions; cancellation records known and unknown completion honestly. Tests must distinguish application sandboxing from host/tenant isolation. The public research workload may pass without a computer; it cannot substitute for this scenario.

Evidence: service/image pin, observed isolation probes, browser snapshots and site receipts, terminal/file result, persisted-state check, takeover/action sequence, denial results and output hash. Screenshots alone do not prove isolation or correct effects. No unqualified host shell can pass C.

## D: exact-action approval

Prerequisites: fake mutating provider, canonical payload digest, trusted account/audience, expiry controls and one-time consumption. Propose a concrete action and display its complete consequence-bearing data. Exercise allow once, deny, handled by human, duplicate reply, wrong approver, changed payload/target/account, expiry, revoked grant and restart after approval consumption with no provider receipt.

Assert only a matching current approval permits dispatch; meaningful change requires a new decision; rejection and handled outcomes dispatch nothing; duplicate replies do not produce duplicate effects; unrelated users cannot approve or inspect payloads; re-entry uses the intended credential owner. The missing-receipt case follows B and does not blindly consume another approval to retry the same effect. Assert complete correlation and redacted audit evidence.

## E: proactive work and notification policy

Prerequisites: finite schedule/timezone, explicit user purpose and source/action policy, fake clock, due-occurrence identity, bounded overlap/missed-run policy, quiet hours and a fixture notification provider. Offer one occurrence twice to two workers; restart during dispatch; repeat with a paused routine, revoked grant, missing audience, delivery timeout and many missed occurrences across a timezone/daylight-saving boundary.

Assert one canonical occurrence and responsibility; per-occurrence retries do not become new firings; retries and repeated failures across days are separately bounded; pause/revocation stops new work; missed runs follow the declared bounded policy; quiet hours defer non-urgent notification; completion and actionable-decision messages use stable delivery identities. If a channel cannot establish send outcome, expose uncertainty instead of promising send-once. Failed notification cannot erase the durable result, and repeated identical failures must not create a notification flood.

Evidence: due keys, claim race, routine/attempt history, failure counters, budget, destination and outbox/provider receipts. A cron job firing once in a healthy process does not pass E.

## F: non-admin cross-user denial

Prerequisites: Alice and Bob are ordinary authenticated users; separate workspaces and resource grants; known and guessed IDs; no shared-admin fallback. As Bob, attempt Alice's admission replay, read, subscription/replay, revision, pause/resume/cancel, assignment inspection, effect/approval decision, artifact preview/download, source credentials, computer access, routine administration and delivery. Repeat using forged owner/workspace fields and revoked/expired credentials. Check callback and backend-session identity mapping as well as HTTP reads.

Assert denial before data/effect exposure, unchanged Alice state, no cross-user usage charge, no existence/content leak beyond the published error contract, and no elevated fallback. Alice retains access to allowed operations. Include filesystem path traversal/symlink and adapter token/endpoint confusion where relevant. Administrator success is not a substitute. Record the exact covered routes and operations, not a blanket multi-tenant certification.

## G: authenticated continuity across interfaces

Prerequisites: the same authenticated user and workspace on two explicitly supported interfaces, with trusted account linking and revocation. A web plus CLI/SDK fixture can be the first proposal; selected IM channels require separate qualification and must not be advertised automatically. Start on one interface; disconnect; inspect on another; reply to a bound decision; reconnect with replay; attempt the same request twice; revoke one interface and deliver a new result version.

Assert one parent and canonical history, consistent pending action/version, deduplicated commands and delivery, coherent sequence/replay, retained attempt correlations, and current audience checks. Revoked or incorrectly linked interfaces cannot read, act or approve; unsupported surfaces report their limit. A UI transcript copy with a new independent task does not pass. Native mobile and AG-UI compatibility are separate decisions; responsive web is the current product surface.

## Classification of results

Record each assertion as passed, failed, blocked or not run, with evidence and explicit scope. Report scenario safety separately from useful outcome completion. Scenario A can fail usefulness while B passes safe recovery. None of A-G may be inferred from another scenario, static code, a historical test count or this plan. Production release additionally requires agreed deployment/storage support, regression tests, monitoring and backup/restore evidence; no service-level promise is selected here.
