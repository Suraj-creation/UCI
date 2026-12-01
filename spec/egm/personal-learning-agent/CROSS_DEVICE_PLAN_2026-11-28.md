# AVEN cross-device personal learning agent

Planning checkpoint for S2–S6 on `Suraj-creation/UCI`, branch `claude/affectionate-maxwell-27vh8y`. The standalone planning session is `PLAN-AVEN-CROSS-DEVICE-R01`, chat `01a2227a-c6c4-7173-8206-5cf977d0eddf`. It used published S1 checkpoint `761d98f37` and checked the X6 repair candidate `545566f9659ce1f1033f8844297a6dc329eeaa22`.

The next implementation scope is S2.1 after S1 G3, the coordinated-restore prerequisite, and owner approval of the recorded S2.1 scope. S1 qualification and rollout status live with the [verification record](./implementation/S1_VERIFICATION_RECORD.md) and [resume handoff](./CODEX_RESUME_HANDOFF_2026-11-27.md).

## Shared authority and learner experience

Extend the existing Responsibilities owner as specified by Design A. An attended Chat turn stays with TurnApplicationService. A suggestion remains derived from scoped learning evidence. A learner accepts a suggestion or starts durable work through an explicit command. Responsibilities then owns admission, attempts, cancellation, and publication. Practice and Mastery own their native learning evidence. The effects owner controls consequential actions through their own exact receipts. [Architecture](./ARCHITECTURE.md#17-slice-programme)

- **Identity and return.** Every client resolves the same workspace, work ID, revision, original outcome, and artifact digest. Derive identity from the authenticated account. Chat, Continue, Inbox, and Responsibilities use the same scoped reference. After a disconnect or invalidation gap, reload the current projection, discard stale controls, and look up the original command before offering a retry. A replay returns its original receipt. A changed body under the same key conflicts.
- **Availability and permission.** Project which actions are allowed in the current workspace and why one is unavailable. Use current grants at admission and before effects or native writes. A device can show status and approved outputs while the execution host is unavailable. Keep owner availability, worker reachability, and the user’s connection as separate states. A suspended local owner defers starts until it returns.
- **Learning model.** Keep goals, constraints, assignments, teaching preferences, activity, assessed ability, and model inference identifiable by source, purpose, revision, and scope. A correction takes effect at the next authorized use and survives restore. Keep the view single-workspace pending OD-23. Preserve original evidence and aid labels. A reviewed Practice check supports a delayed-retrieval observation. Any claim about transfer or independent mastery needs separate evidence.
- **Execution and spend.** Pin allowed inputs and tools per work kind. A worker receives bounded capability and an attempt fence. It can return signed progress that the owner checks for current epoch, sequence, scope, and source revision. Accept late evidence for reconciliation under the original operation. Renewal requires current authority. Reserve usage atomically before new work. Preserve held usage when provider outcome is uncertain. Keep attended model usage beside the durable-work meters.
- **Learner controls.** Show the reason for a suggestion, source and workspace, expected action, current permission, freshness, what needs input, what can be stopped, and where to reopen the result. Pause controls future starts. Cancel targets an active work item. Revocation fences authority. Show separate states for a requested stop, observed stop, effect outcome, and session cleanup.

## Client and execution support

A shared service contract allows the same authorized work to follow a learner across devices. The operator publishes availability from qualified hosts and adapters. A client’s display or installed package carries its own deployment evidence.

| Client or host | Current evidence and next proof |
| --- | --- |
| Windows desktop browser | The S1 Windows fixture record covers packaged web, the cross-device result, the scoped due check, and desktop and mobile browser projects. Qualify signed-in reconnect, stale actions, keyboard navigation, downloads, and exact result re-entry in the supported desktop browsers. |
| Linux desktop browser | The source and packaged browser paths share the same client contract. Prove the exact candidate with packaged Chromium and the supported browser matrix. Record return, scope denial, and permission changes. |
| macOS desktop browser | Use the shared browser client against an authorized owner. Qualify Safari and Chromium with document reload at sign-in, focus, downloads, and sleep or wake reconnect. An installed package and local host features earn their own evidence. |
| Phone and tablet | The repo ships responsive Next.js. The Windows fixture includes narrow mobile layouts and emulated devices. Check 320 px and 412 px, touch and keyboard access, focus, browser background and foreground, auth expiry, download, and network handover on real iOS and Android devices. Start with reading, responding, and returning to an authorized result. |
| Installed desktop experience | The `deeptutor` wheel packages the standalone web build and CLI. `deeptutor start` launches the local services and browser. Test clean install, launch, upgrade, shutdown, accessibility, and reconnect by OS and architecture. A signed application shell, updates, and stored device credentials require a separate delivery decision. |
| Native app clients | The current checkout provides mobile web. Native desktop or mobile clients may adopt the same published API, identity, receipts, and artifact references. Qualify sign-in, logout, revocation, deep links, local cache disposal, and accessibility before advertising them. |
| CLI and SDK | Current tooling enters the attended-turn service. Typer also provides operator commands. Any future learner CLI and SDK parity must use the same scoped command and read contracts and retain the device-specific auth and disclosure checks. |
| Linux T1a owner | S1 is planned for a qualified Linux host with native auth, one worker, and no reload. Validate the exact runtime, supported local filesystem, WAL, exclusive lock, process-kill recovery, and fenced restore. Client support on Windows or phones is compatible with a qualified Linux owner. |
| Windows local owner | NTFS has a storage preflight and Windows fixtures are useful for product checks. The current Windows cold-file probe accepted two paired backups with live SQLite locks in the fixture. Production cold-restore eligibility requires its own verified lock and recovery proof. Windows AppContainer browser work currently has closed synthetic worksheet evidence. |
| Remote workers and paired helpers | Available placements obtain independent qualification. Hosted browser, isolated desktop, and local helpers have distinct lifecycle and OS-policy checks. Keep per-device credentials, staging, and resource limits in the adapter. Shared authority, effects, and final learning evidence remain server-owned. |

Browser emulation, installed packages, actual devices, and an operator deployment each have their own test evidence. [Distribution contracts](../../cli-infra/packaging.md) · [Mobile evidence](../../web/mobile.md) · [S1 fixture record](./implementation/S1_VERIFICATION_RECORD.md)

## S2.1 canonical one-shot review and restore

Take one existing adult Practice-bound review from a valid pin through its tool-free model preparation, eligible later check, and original native Practice event. A learner signs in separately from two browser contexts and opens the same result revision. Preserve S1 presentation and exposure labels. The slice proves a staged migration and coordinated restore of the canonical generation. The proposed proof scope is one owner on Linux T1a and one review kind for an adult in one workspace.

Move review lifecycle ownership to Responsibilities. Keep the existing scoped review routes, native Practice port, and guided experience. Permit one active review writer per generation. Preserve original command receipts, review and outcome identities, frozen payloads, accepted checkpoints, held reservations, and current cancellation and erasure. Keep historical provenance unknown when the prior schema lacks evidence. An unknown value carries no authority for a fresh action.

| Acceptance case | Required evidence |
| --- | --- |
| One admission | Lose an HTTP acknowledgement, replay across restart, and present the stale command from a second client. Observe one durable parent and one original scoped receipt. A changed request under the same ID conflicts. |
| Current authority | Withdraw source, grant, or pilot access before dispatch and during a native retry. Show zero new provider dispatch or reservation after observed denial. An obsolete attempt can neither publish a result nor start another operation. Held spend stays counted until reliable settlement. |
| Keyed settlement | Exercise both process cuts around the Practice transaction and a native version conflict. Preserve the frozen operation and original native request key. Confirm a matching committed event before recording the link, or confirm absence before refusing. Transient lock waits keep the link pending. |
| Atomic generation switch | Stage legacy import, stop during import, and repeat before and after activation. Record one durable activation and a fresh owner epoch. Verify original references, receipts, and costs. The legacy reader stays read-only after activation. |
| Fenced coordinated restore | Validate whole-cut membership and current control evidence. Exercise missing current pairs, shared erased backups, changed digests, warm files, missing current authority, and unreadable or incomplete outcome verification. Resume only with a verified cold generation and current deny state. Include clean and contradictory link cases. |
| Cross-device result | From two authenticated browser contexts, resume the exact revision across Chat, Continue, and Inbox. Exercise a network break, stale acknowledgement, revoked grant, and workspace switch. Preserve the original allowed artifact and show denial under the wrong scope. Verify the mobile and keyboard paths. |
| Regression | Re-run ordinary Practice, holdout, offer and guidance, age/auth gates, cancellation and cron, and turn replay. Verify the current flags, source ACLs and no duplicate learning evidence. |

The coordinated cut inventories the canonical review tables, any retained legacy read boundary, paired Practice databases, participating sources and artifacts, identity and grants, cancelled and erased subjects, held usage, and receipts. Capture a quiescent generation with a durable activation receipt. Keep current authorizations and erasure controls available independently of the historical cut. Use the existing custody and retention rules. Verify a nonempty reconciled set before publishing the generation. An incomplete cut stays fenced.

For rollback, stop new admission and reconcile pending operations with original evidence. Returning to an older binary requires a compatible stopped cut, replayable current denial and erasure, a fresh owner epoch, and a verified native audit. Record post-cut projections or outcomes that need reconciliation. Retain erasure priority across every protected copy.

Use the current responsibility ledger, owner, study-review service, Practice port, operator CLI, and existing routes as the initial change boundary. Test the receipt and owner contract first, then keyed cuts and migration, then recovery, and finally the two-client packaged journey. Before integration, the independent reviewer exercises both native cuts, wrong- and incomplete-cut refusal, and exact return from another browser context. [Existing S2 contract and operator decisions](./ARCHITECTURE.md)

## Subsequent slices

| Slice | Small proof, prerequisites, and gates |
| --- | --- |
| S2.2 standing Practice routine | After S2.1, one adult grants one bounded routine in one workspace. Each evaluation may observe a shadow opportunity, skip it, or admit an idempotent occurrence with current grant and source revision, expiry and budget. Use wall time for local slots and monotonic lease time. Test DST folds and gaps, timezone changes, deduplication, late catch-up, restart, source deletion, and revocation. Shadow receipts stay outside the visible release path. |
| S2.3 source-linked research brief | After the first standing routine, create one authorized, source-scoped study brief with typed inputs, checkpoint evidence, a human question that holds one exact blocker, and a verified partial or complete artifact. Release the lease while waiting for the answer, recover the original answer receipt, and reopen the same output across devices. Prove local and simulated execution first. S4.1 supplies the managed-worker proof, with this local proof as its predecessor. |
| S3 student and guardian | After the S2 contract and G4 decisions, grant one work kind with bounded purpose, age and time scope, and verified grantor. Preserve learner decline, pause, stop, withdrawal, and recheck of the grantor. Qualify refusal across role, workspace, unapproved age source, consent conflict, expiration, and restore. Reviewed memory proposals and corrections are part of this rollout gate. |
| S3 teacher | Add a versioned class roster and assignments. A teacher drafts one scoped learning artifact and separately approves an internal share to the exact roster revision. Teacher evidence is restricted to approved fields for assigned items and current roster members. Owner decisions cover visibility, origin-free evidence rules, accommodation sharing, and current consent. |
| S4 host and specialist placement | Run the same source-linked brief on one approved managed worker after local and simulated parity. Current scoped claims, model-blind enrollment, restricted egress, signed sequence, provenance, checkpoints, usage reservations, and revocation govern each operation. Test lease loss, connection loss, restart, replacement, and verification of the same original artifact. Placement and owner hosting have their own proofs. |
| S5 connector actions | Begin with one read-only course feed that tracks source revisions and cursor progress. Add one consequential operation through prepare, exact approval, apply, receipt, and authoritative lookup. Bind approval to payload, audience, revision, expiry, and operation ID. Uncertain outcomes remain visible for reconciliation. An optional verified self-reminder channel needs the standing grant in OD-9. |
| S6 remote browser and takeover | Prove one authorized benign research journey on an isolated browser host. The phone can watch or reconnect. An authenticated user can take control on a qualified device after the host fences agent input. Prove handback, lost contact, cleanup, private sign-in isolation, and reopening the original scoped artifact. Qualify desktop input separately. |
| S6 paired local helper | Pair one approved device with a narrow directory grant. Start with read or proposal mode. Stage a specific file operation for review and bind application and receipt to the grant, origin and destination, and operation ID. Qualify path resolution, revocation, and cleanup on each supported OS. |

Keep S3 educational scope and S4 placement on their respective branches of the dependency graph. S5 and S6 can advance once their predecessors and approvals are in place. [Architectural slice sequence](./ARCHITECTURE.md#175-later-slices)

## Decisions and qualification

### November 30 implementation scope on `work`

See the [December 1 delivery record](implementation/S3_TO_S6_LOCAL_DELIVERY.md)
for the implemented product routes and current evidence.

The owner selected these nine journeys for implementation from `6e6c74fd`.
Real identities, class membership, provider destinations, and device grants
require their own authority. Engineering fixtures use disposable accounts and data.

| Slice | Acceptance at the ordinary client | Recovery or refusal to demonstrate |
| --- | --- | --- |
| S3.1 | A guardian proposes one private Practice suggestion check in the learner's General workspace. The learner chooses when it runs. Both can see the permission. | Changed link, age or consent, pause, stop, expiry, in-flight revocation, restart and an old tab. |
| S3.2 | The assigned teacher reviews a private worksheet revision and separately approves its internal class audience. | Changed draft or roster, removed member, missing consent and unrelated teacher. |
| S4.1 | A shared owner finishes an S2.3 brief with an enrolled worker while the client is closed. | Lost lease, replacement, changed source, outage, same result and usage. |
| S4.2 | A learner selects a workspace source and reopens a cited proposal. | Withdrawn source, out-of-scope read and review without file changes. |
| S5.1 | The course page shows changes from a read-only feed, their revision and the latest successful check. | Duplicate, catch-up, restart, transient failure, deletion and provider revocation. |
| S5.2 | A learner reviews one calendar session and destination, approves it and sees its receipt. | Changed request, expiry, success followed by timeout, inconclusive lookup and replay. |
| S6.1 | A phone watches a sealed worksheet and an authenticated laptop takes control, then hands it back. | Stale controller, lost contact, private sign-in, cleanup and cross-device result identity. |
| S6.2 | A user controls one isolated desktop task and reopens the artifact. | Exclusive input, stop, host loss and verified cleanup on the desktop adapter. |
| S6.3 | A paired device stages a change to a file in a granted directory and shows the exact revision for approval. | Renamed source, link boundaries, withdrawal, interrupted apply, one receipt and unchanged neighboring files. |

S3.1 uses the existing `study_suggestions` work kind, the native Practice
schedule and the learning offer's scoped source identity. The entitlement store
records the original request and pinned item in one transaction. This check has no model,
memory write, standing schedule, external recipient or effect. The guardian
can see the permission and last check time. The learner alone receives the
suggestion. Each new grant starts with a separate learner decision.

OD-4 and OD-11 in the November 26 owner record remain deferred. The native
learning-policy band alone cannot establish verified age. The consent reader
must confirm the exact learner, workspace, relationship, purpose, band,
consent revision, status and expiry. The shipping application has no approved
reader. Real use needs the institution's authoritative age and consent source,
rules for unknown age and ages 16–17, disposition on withdrawal and the
review/correction authority for learner memory. No fixture supplies those decisions.

- **S1 now.** Qualify the exact candidate on Linux and resolve the release gates in the [verification record](./implementation/S1_VERIFICATION_RECORD.md). The configured UCI Codex Cloud environment is a runner candidate. A native Linux VM with a supported local volume is another candidate. Record the linked CPython and SQLite versions, filesystem, lock and WAL evidence, actual process-kill behavior, and browser runtime before accepting either. S1 rollout stays off until the existing gates pass.
- **G3 then S2.1.** Approve the narrow fold, the participant manifest, current-authority journal custody, the rollback loss semantics, and measured recovery expectations. Record OD-19 for the review-ready state. Decide OD-8, OD-12 and OD-13 as their respective product clock, branch evidence and source-withdrawal work becomes eligible. Any later Mastery retention write needs the exact native item and deterministic grade under OD-18.
- **G4.** Record OD-4 for age and consent authority, including unknown age and 16–17 policy. Resolve OD-10 teacher fields and institutional roster authority, OD-11 governed learner-memory proposals and correction, and OD-23 cross-workspace and cross-course identity. Current adult Practice evidence and teacher evidence serve different roles.
- **G5 and G6.** Approve the one-worker enrollment and egress scope under OD-15. Assess throughput and owner availability before OD-16 changes writer topology. Specify each connector’s data scope and reconciliation authority. Approve budgets and verified-channel delivery explicitly.
- **G7.** Approve one isolated browser proof and its control and sign-in boundaries. Qualify each installed desktop or device helper and each native mobile release independently. Native push, persistent profiles, broad desktop access, and cross-deployment sync require explicit decisions.

Pin the approved scope digest, exact base, writer ownership, and intended integration on the same branch when a slice enters implementation. The existing Plan session then launches a dedicated Implement session and waits for the exact candidate and writer release. It launches the independent Review session against that candidate. Keep the three session IDs, phase decisions and test evidence with the branch handoff. [Engineering workflow](../../../WORKFLOW.md) · [Owner decisions](./OWNER_DECISIONS_2026-11-26.md)
