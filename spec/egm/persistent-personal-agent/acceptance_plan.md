# Current local A-G acceptance plan

Corrective update: 2026-11-04. Newly authored prerequisites and assertions based on the handoff's A-G capability index. These are not recovered original assertions. All scenarios are **specified, not executed**. A documentation check does not change that state.

## Common prerequisites and evidence

Use a disposable configured host, a store whose transaction/claim behavior is under test, synthetic non-admin users Alice and Bob in separate workspaces, finite limits, pinned adapters, deterministic clock/failure controls and observable fake providers for effects. No private accounts, paid enrollment, real outbound messages or production outage is needed for the controlled fixture. Scenario C additionally needs a real isolated computer and controlled test site; a fake screenshot cannot pass it. Later live provider/channel qualification has its own account/grant and spend configuration.

Each run records case/configuration version, source commit, host/store/backend versions, user/scope, parent/assignment/attempt/action/artifact/delivery correlations, event/checkpoint sequence, effect counts, usage/reservations, actual assertions and exceptions. Retain redacted raw receipts and output versions. Denied access logs must avoid leaking another user's content or revealing object existence. Exported evidence must itself obey owner/audience scope.

For the focused refinement, also retain parent state/record/scope versions and transition actor/guards; specialist envelope/capability and escalation decisions; observed availability/freshness; and proactive policy/opportunity/attempt/delivery identities. These are additional proposed assertions within A-G, not a new scenario set or evidence of success. U2 alone cannot establish the full platform.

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

Exercise `proposed` without dispatch, accepted receipt, planning, running, waiting/resumption, and valid completed/partial/failed classifications. Reject unlisted or unauthorized edges and a specialist's attempted parent completion. Attempt out-of-envelope source/tool/account access and undeclared subdelegation; assert denial, a bounded escalation request to the parent, no self-grant, and result validation against the current envelope/output contract. A claimed specialist success with unsupported evidence must not satisfy its assignment. Lifecycle closure fixtures need useful verified partial, exhausted/no-useful-result failure, and an unresolved decisive effect that blocks completion.

## B: interruption and unknown effects

Prerequisites: deterministic fake effect provider with an observable call ledger and optional idempotency/lookup modes, two workers and controlled crash points. Steps: checkpoint track 1; interrupt track 2; restart under new authority; inspect old/new attempts; attempt a stale checkpoint. Repeat before dispatch, after dispatch with lost reply, after reply before checkpoint and after artifact publication before notification. Repeat with lookup unavailable, expired idempotency retention, revoked grants, cancellation and exhausted budget.

Assert LOCAL-W06 through LOCAL-W12: same parent, preserved completed evidence, retained failures, bounded replacements, stale-owner rejection and no blind repeat of an unknown effect. For the one-write/lost-reply case, assert exactly one provider effect when lookup or qualified idempotency resolves it. Where it cannot be resolved, assert no automatic second send and a visible pending decision. Never call that case successful delivery merely because it avoided duplication.

Evidence: crash-point log, parent/attempt history, before/after evidence digests, fencing rejection, intent/reconciliation receipts, external call counts and aggregate usage. Fake-provider success establishes orchestration behavior only, not a live provider guarantee.

Test duplicate admission and conflicting payloads, concurrent scope revisions and stale control commands; retain old acceptance, spend, results and uncertain effects after an approved revision. Incompatible queued work/approvals must be fenced/invalidated. Reopening terminal work needs explicit new-scope admission; a failed child alone cannot fail the parent. Pause must survive restart; cancellation with an in-flight effect prevents new forward dispatch yet retains receipt/reconciliation obligations, including late success that must not silently reactivate work.

Separate browser closure, application restart, worker death, host sleep/unreachability and storage/host loss beyond the declared persistence boundary. Assert A-level records survive only within qualified storage guarantees; B-level recovery reconstructs dispatch and reconciles effects when infrastructure returns; C-level availability is never inferred from A/B. During unreachable/stale host contact, the user sees last observed state/checkpoint and unknown/unavailable execution, not confirmed active progress. Host return must not clear user pause/cancellation. A restore test needs a recorded consistent boundary and old-authority fencing, rather than assuming a conversation backup preserves all effects.

### B-LR01: paused scope revision

Specified, not executed. Begin with a paused responsibility; admit a valid owner-approved scope revision without resume authorization. Assert the accepted scope version changes, parent remains `paused`, incompatible work/approvals are fenced and no forward dispatch occurs. Repeat with explicit revision-plus-resumption authorization; retain distinguishable, version-bound revision and resume decisions. Renew eligibility only after current scope, grants, reservations, unresolved effects and authority checks pass. Race revision/resume/pause and replay a stale command: an obsolete expected scope/record version cannot clear the pause or authorize changed work. Revision cannot erase cancellation, uncertain effects, reservations or approval guards. Separately retain the cancelled-work rule: without explicit reopening authority, the revised scope remains a proposal and cancellation is unchanged.

### B-LR02: stale-worker new effect dispatch

Specified, not executed. Worker A holds valid authority, then its lease expires or authority is revoked/replaced; worker B acquires current authority. A attempts a new mutating effect with a different action identity. Assert rejection at the enforced dispatch boundary before provider execution and an unchanged provider effect count. Also reject A's duplicate send; a duplicate-request/idempotency test alone cannot satisfy the new-action assertion. Idempotency, best-effort cancellation or a documented weak backend cannot qualify missing fencing for that effect class. Separately allow an earlier, legitimately handed-off effect to finish after pause/cancellation/lease loss; record and reconcile its receipt against the original action and attempt, without attributing it to B or blind repetition. Exercise confirmed effect, failed-without-effect and unknown outcomes, lookup unavailability and idempotency outside its documented scope/retention. Report unsupported remote cancellation honestly.

### B-LR03: outstanding execution without current worker ownership

Specified, not executed. Leave authorized assignment execution outstanding, expire its worker lease, delay replacement acquisition, keep the remote effect uncertain and make host observation stale. The last-observed parent may retain `running`; assert it means outstanding execution within that revision, never proof of a current lease, available host or useful progress. Display active/expired/absent/unknown ownership, authority/fencing version, host/dependency observation, last meaningful checkpoint, freshness and unresolved attempt/effect separately. When the controller establishes no eligible forward work or independent assignment can progress, assert transition to `waiting` with the blocker. On infrastructure return, reconcile the original effect and recover only eligible work after current scope/control, grant, reservation and authority checks; do not clear a user pause or cancellation.

### B-LR04: limited reconciliation after terminal partial/failure closure

Specified, not executed. Reach explicitly authorized `partially_completed` or `failed` closure while a named effect remains unresolved; exercise both classifications with the appropriate useful-subset/no-useful-subset evidence. Deliver a late provider receipt and assert bounded maintenance records it against the original action/effect and attempt, appending evidence without reopening or silently changing the terminal parent. Deny new assignments, replacement forward effects, new scope work and unapproved spend. Check current identity/workspace, retained policy/grants, original identity, expiry/revocation, recovery reserve and aggregate limits; retain audit/evidence. Repeat with lookup unavailable and recovery reserve exhausted: further automated maintenance stops, no blind retry occurs and the unresolved obligation remains visible for an informed decision. Independently revoke/expire lookup authority and assert denial. Passive receipt recording remains subject to retained authority and limits, cannot bypass exhaustion and must not itself initiate provider calls. These are maintenance assertions, not a new state, responsibility or service.

## C: actual isolated computer and human control

Prerequisites: a real qualified isolated browser/desktop with terminal and file interfaces, scoped credentials or no credentials, two tenant fixtures, declared network/filesystem limits and a controlled site requiring interaction. Use a local controlled website to fill a form, save a generated file, inspect it in the terminal and export it through scoped artifacts. Persist the profile/workspace across one declared restart boundary. Give the human control during a queued agent action; release it and require a fresh snapshot before further agent input.

Assert browser interaction changes the controlled site's state; exported bytes match; allowed profile/workspace state persists at the promised boundary; Bob cannot inspect Alice's computer/profile/files; a forbidden path/network target is denied by the execution boundary; revocation prevents further agent input; takeover blocks stale actions; cancellation records known and unknown completion honestly. Tests must distinguish application sandboxing from host/tenant isolation. The public research workload may pass without a computer; it cannot substitute for this scenario.

Evidence: service/image pin, observed isolation probes, browser snapshots and site receipts, terminal/file result, persisted-state check, takeover/action sequence, denial results and output hash. Screenshots alone do not prove isolation or correct effects. No unqualified host shell can pass C.

Before provisioning, test the capability router with assignments sufficient for API-only or scoped-file execution, a required interactive browser step, and an isolated terminal/computer step. Record narrower options and why the selected privileges/isolation suffice. Deny browser-to-shell, account and network escalation when the envelope forbids it. Check named credential owner, egress/private-target controls, filesystem roots, session expiry and scoped export; replacement sessions must not reset budget or lose effect uncertainty. Exercise revocation, takeover followed by fresh-state revalidation, qualified session recovery, TTL cleanup and cleanup failure reporting without deleting required evidence. These assertions cannot be passed by configuration labels alone.

## D: exact-action approval

Prerequisites: fake mutating provider, canonical payload digest, trusted account/audience, expiry controls and one-time consumption. Propose a concrete action and display its complete consequence-bearing data. Exercise allow once, deny, handled by human, duplicate reply, wrong approver, changed payload/target/account, expiry, revoked grant and restart after approval consumption with no provider receipt.

Assert only a matching current approval permits dispatch; meaningful change requires a new decision; rejection and handled outcomes dispatch nothing; duplicate replies do not produce duplicate effects; unrelated users cannot approve or inspect payloads; re-entry uses the intended credential owner. The missing-receipt case follows B and does not blindly consume another approval to retry the same effect. Assert complete correlation and redacted audit evidence.

Attempt to treat a specialist escalation or parent-generated "approved" message as a new grant: it must fail without the relevant grantor and current scope/envelope. Scope revision, credential change and human takeover must revalidate any pending exact action; an old version's decision must not authorize changed work.

## E: proactive work and notification policy

Prerequisites: finite schedule/timezone, explicit user purpose and source/action policy, fake clock, due-occurrence identity, bounded overlap/missed-run policy, quiet hours and a fixture notification provider. Offer one occurrence twice to two workers; restart during dispatch; repeat with a paused routine, revoked grant, missing audience, delivery timeout and many missed occurrences across a timezone/daylight-saving boundary.

Assert one canonical occurrence and responsibility; per-occurrence retries do not become new firings; retries and repeated failures across days are separately bounded; pause/revocation stops new work; missed runs follow the declared bounded policy; quiet hours defer non-urgent notification; completion and actionable-decision messages use stable delivery identities. If a channel cannot establish send outcome, expose uncertainty instead of promising send-once. Failed notification cannot erase the durable result, and repeated identical failures must not create a notification flood.

Evidence: due keys, claim race, routine/attempt history, failure counters, budget, destination and outbox/provider receipts. A cron job firing once in a healthy process does not pass E.

Add event-driven and contextual fixtures under [the admission contracts](execution_and_security.md#proactive-admission-occurrences-and-attention). Reject forged/unapproved event sources and out-of-scope contextual goals; the latter can produce only a proposal. Match authenticated redelivery and equivalent semantic events to one opportunity, and bind contextual work to the current parent/scope plus opportunity/evidence version and cooldown. Attach authorized contextual work to the existing parent instead of silently creating another responsibility. Race schedule/event/context opportunities for the same goal; bound feedback chains, overlapping work, event catch-up, scans and aggregate consumption. A completed briefing with failed notification must reuse its output and retry/reconcile delivery only. Inspect quiet-period deferral, explicit urgent exceptions, notice coalescing and human policy revocation. Event/semantic identity rules must be specified for the tested source; this is not a claim of perfect deduplication for arbitrary events.

Create two distinct pending action/version notices before another artifact version exists: each must have its own subject-bound identity. Retry one notice after lost acknowledgement using that same identity, without suppressing the other notice, regenerating work or blindly resending an unknown remote effect. Artifact-delivery keys must not be treated as universal keys for every notice.

## F: non-admin cross-user denial

Prerequisites: Alice and Bob are ordinary authenticated users; separate workspaces and resource grants; known and guessed IDs; no shared-admin fallback. As Bob, attempt Alice's admission replay, read, subscription/replay, revision, pause/resume/cancel, assignment inspection, effect/approval decision, artifact preview/download, source credentials, computer access, routine administration and delivery. Repeat using forged owner/workspace fields and revoked/expired credentials. Check callback and backend-session identity mapping as well as HTTP reads.

Assert denial before data/effect exposure, unchanged Alice state, no cross-user usage charge, no existence/content leak beyond the published error contract, and no elevated fallback. Alice retains access to allowed operations. Include filesystem path traversal/symlink and adapter token/endpoint confusion where relevant. Administrator success is not a substitute. Record the exact covered routes and operations, not a blanket multi-tenant certification.

Include envelope inheritance/escalation, capability routing, credential references/session cleanup, event-source subscription, contextual scans, opportunity deduplication and policy/quiet-period administration in that denial matrix. Wrong-user event or callback identities cannot create work, charge budget, disclose memory/evidence or take over a computer in Alice's scope.

## G: authenticated continuity across interfaces

Prerequisites: the same authenticated user and workspace on two explicitly supported interfaces, with trusted account linking and revocation. A web plus CLI/SDK fixture can be the first proposal; selected IM channels require separate qualification and must not be advertised automatically. Start on one interface; disconnect; inspect on another; reply to a bound decision; reconnect with replay; attempt the same request twice; revoke one interface and deliver a new result version.

Assert one parent and canonical history, consistent pending action/version, deduplicated commands and delivery, coherent sequence/replay, retained attempt correlations, and current audience checks. Revoked or incorrectly linked interfaces cannot read, act or approve; unsupported surfaces report their limit. A UI transcript copy with a new independent task does not pass. Native mobile and AG-UI compatibility are separate decisions; responsive web is the current product surface.

Use desktop web and phone web as two views of the same responsibility, alongside whichever CLI/SDK surface is qualified. Verify the user can inspect the same plan, completed assignments, artifacts, observed availability and pending decisions, continue the conversation and pause/cancel without a second parent. Approval is exercised only on a supported qualified surface. On an offline/stale view, reject an outdated action/scope decision, disclose freshness, and reconcile replay rather than silently applying a command to the new version. Include cross-interface revision/pause/cancel races and ensure the user's scoped identity/memory continuity does not grant broader resource access.

## Classification of results

Record each assertion as passed, failed, blocked or not run, with evidence and explicit scope. Report scenario safety separately from useful outcome completion. Scenario A can fail usefulness while B passes safe recovery. None of A-G may be inferred from another scenario, static code, a historical test count or this plan. Production release additionally requires agreed deployment/storage support, regression tests, monitoring and backup/restore evidence; no service-level promise is selected here.


## Slice 1 implementation delta — 2026-11-12

The preceding source snapshot and historical claims remain unchanged. This dated addition describes the reviewed tracking slice; final whole-slice review is pending.

The earlier “specified, not executed” A–G matrix remains the full-platform status. The following narrow assertions now have real first-slice evidence on Windows 11/NTFS; they do not pass an entire A–G scenario or amend the81 readiness rows.

| Scoped assertion | Actual evidence | Full scenario still needed |
| --- | --- | --- |
| Tracking acceptance and guarded controls | Each desktop/emulated Pixel 7 run admits, pauses, revises while paused, resumes, cancels and explicitly reopens with current versions. | Useful A/U2 research, assignments, artifacts and completion evidence. |
| Original outcome and intact restart | Real postcommit response 503, actual tagged SQLite receipt SELECT denial, original matching live pause frame before reload, later same-ID GET; four whole-ASGI restarts/five successful exits preserve marker/store/receipts and six replay cursors/project. | Full B worker/host/store/fencing/external-effect cases, B-LR02–04. |
| Native denial and compatibility | Separate workspace and second ordinary user denied detail/receipt/mutation/feed; manual board unchanged; 141 named compatibility cases pass. | Complete F attack/revocation/channel/grant coverage and release qualification. |
| Interface truth and ownership | Current HTTP cut independent of SSE; no auto POST retry; unknown retained; all handles/jobs 0 and owned home/dependency link removed. | Complete G parity/freshness/audience/approval cases; physical mobile and other channels. |

No actual isolated computer C, exact consequential-action D or proactive E execution was attempted. Providers/accounts/actions remain disabled. Full retained scope remains: actual planning/execution and separately operated workers/specialists; claims, durable checkpoints and source fencing; unknown original external effects and provider-qualified reconciliation; aggregate parent/grant/account resource and money reservations; consequential payload/account/target/version approvals and grants; scheduled/event/contextual standing proactivity, matching/occurrences/attention; real isolated computer C, credentials/egress/revocation/takeover/cleanup; other-channel/native approval parity; useful U2 three-resource research and delivered artifacts; governed memory/artifact publication/correction/deletion/retained-copy/backup/restore; D14/governance and production availability/qualification. No tracking receipt, avatar, timer or source-example lease closes these obligations. U2/LOCAL-W01–20, CAP-01–10, all A–G and GF-01–12 retain prior evidence/status and require their full acceptance evidence.

Use [public evaluation instructions](../../../docs-for-user/responsibility-lifecycle-evaluation.md) and [results](implementation/slice_01_results.md) for exact runtime/commands/cutpoints and original failures. Final whole-slice independent review and owner inspection are still pending; scoped task approval is not owner acceptance or production activation.


## Slice 2 implementation delta — 2026-11-15

The earlier text, the Slice 1 delta and the “specified, not executed” A–G matrix remain unchanged. This dated addition names the narrow assertions the synthetic planner handoff exercises; the slice's independent implementation review and its results record (`implementation/slice_02_results.md`) are still being completed, so no assertion below is claimed as passed and no A–G scenario is passed. Evidence is on a single Linux host for the process cases; other hosts are not run unless the results record says so. Design: [Slice 2 design §5](implementation/slice_02_planner_handoff_design_2026-11-15.md#5-evidence-the-slice-must-produce).

| Scoped assertion | Tests that exercise it | Full scenario still needs |
| --- | --- | --- |
| Duplicate or lost claim replies and an owner crash after commit return the original attempt; two concurrent claimers make one owner | `test_handoff_ledger.py`, `test_handoff_owner.py`, `test_handoff_process.py` | B worker/host/store/fencing cases with an unmediated kind and external effects. |
| Stale fence, attempt, scope, control, instance or incarnation, and a write after lease expiry, are refused; a killed worker's checkpoint survives and the replacement continues from it with a matching digest | `test_handoff_ledger.py`, `test_planner_worker.py`, `test_handoff_process.py` | Stop-confirmed recovery for work that can act outside the owner (FX-AGE-01/02/04). |
| Pause, cancel, revision and account removal close the open attempt and prevent new work; pause then resume reuses verified checkpoints and never replans a recorded proposal | `test_handoff_ledger.py`, `test_handoff_process.py` | Complete D grant, revocation and takeover cases. |
| Reads never write; expiry shows as `expired` until the owner's sweep or a worker write commits the fence; restart closes old attempts before accepting worker commands | `test_handoff_ledger.py`, `test_handoff_owner.py`, `test_handoff_http.py` | B recovery with a real dispatcher and reconciliation. |
| Credential separation, signed requests and responses, replay and challenge handling, loopback-only listener, registration pinned to the store, worker import and audit-hook limits | `test_handoff_wire.py`, `test_handoff_listener.py`, `test_handoff_registration.py`, `test_planner_worker.py`, `tests/architecture/test_import_boundaries.py` | F attack and revocation coverage beyond the two new surfaces; operating-system isolation of worker hosts. |
| A second ordinary user cannot read another's handoff view; discovery reveals no scope content; the view names its parent cut; user controls meet their deadline while a worker runs at maximum rate | `test_handoff_http.py`, `test_handoff_access.py`, `test_handoff_process.py`, web model and section tests | G parity, freshness and audience cases on other channels; a real desktop and Pixel 7 browser run of the section (not claimed here). |

Requirement coverage if the evidence is produced, all partial and for subordinate records only: D03 access, D05, D07; CAP-01 and CAP-04; LOCAL-W06, W07, W08, W09 (checkpoint reuse only) and the canonical-write half of W11; B-LR01 and B-LR03's display rule; GF-07 and GF-11; scenario F for the two new surfaces only. Not covered: LOCAL-W04, W05, W10, W12; CAP-02; GF-04; B-LR02's new-effect half and B-LR04 (need the dispatcher); every A, C, D, E scenario. Under S2-D3 C, fixtures FX-AGE-01, FX-AGE-02 and FX-AGE-04 are not satisfied by this slice: fence-on-expiry is valid only for owner-mediated work, and the synthetic plan is not adopted, so the parent stays `waiting` with blocker `execution_unavailable`. The shared secret is evaluation-grade. Retained in full: actual planning and execution, workers that can act outside the owner, provider-qualified reconciliation, resource reservations, consequential approvals, proactivity, isolated computer C, and the A, C, D, E and B-LR02/B-LR04 obligations of the earlier text.
