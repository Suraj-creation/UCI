# Coworker and personal-agent experience

Design for the 31 capabilities requested on November 22, 2026. The baseline is work at 3abc45bc3. [Capability inventory](../../../../research/research/aven/existing-capability-inventory.md) · [Build order and checks](IMPLEMENTATION_PLAN.md) · [Shared screen design](SYSTEM.md) · [Existing execution contract](../execution_and_security.md) · [Owner decisions](../drafting/owner_decisions.md)

Study Suggestions passed the packaged Linux test. B1 still needs evidence from consenting learners. The parallel workstream owns preparing a private review from an exact Mastery or Practice offer. This programme begins in conversation history and consumes that other work only through its verified contract. Use a separate checkout and branch.

## The experience

Each return answers one of three questions. **Where was I?** Continue restores a place. History finds a place the person did not save. **What needs me?** Inbox opens the exact question or decision and explains whose authority it needs. **What did AVEN do?** Responsibilities shows the accepted goal, last verified step, available result and unresolved actions. The same record opens from the native conversation, Inbox or a later authorized surface.

An enrolled adult finds an earlier learning discussion, confirms a question using that source, and leaves. Their phone can reopen the exact progress. At return, the owner checks the criteria and citations, accepts or revises the result, and downloads the entitled version. Later, an authorized event can initiate the same kind of work. A device, voice session, connector and channel each keep their own permission and revocation. Guardian, class and institution rollouts follow the existing approval rules.

## Architecture choice

| Approach | Consequence |
|---|---|
| Extend the native journey one complete slice at a time | Existing Chat, History, Continue, Inbox and Responsibilities keep their roles. Each slice proves its UI, authorization, recovery and result together. |
| Build a separate personal-agent destination and runtime | A single screen could tell a simpler story. Parallel permissions, work state and recovery would have to stay consistent with the native product. |
| Integrate a new execution platform first | A later option for a workload needing a special host. It puts basic study usefulness behind a host, credential, cost and stop decision. |

Use the first approach. A new service earns its place only when a concrete operation cannot use an existing owner. Reuse the current theme and primitives. Give more room to the current work and its next action.

```mermaid
flowchart LR
    S["Chat, History, Inbox, and linked surfaces"] --> P["Scoped view or explicit command"]
    P --> C["Conversation and workspace owners"]
    P --> R["Responsibility owner"]
    T["Authorized source, schedule, or event"] --> R
    R --> W["Bounded attempt and reservation"]
    W --> V["Checked result and source references"]
    W --> A["Exact action review"]
    A --> D["Approved operation and original receipt"]
    V --> P
    D --> P
```

### States users can act on

Opening work, checking an original receipt and downloading an entitled revision are reads. Answering a question, accepting a brief, approving a consequential action, accepting a result, stopping a run and resuming it are explicit commands. “Needs your answer” and “Needs your approval” have separate links and receipts. “Ready to review” can coexist with “Delivery unknown.” A paused schedule can have a recent completed result. “Stopping” changes to “Stopped” only when the host confirms it. Give the last checked time and next useful action when they change what the user should do.

The native owner resolves every link. Preserve search terms and permitted local drafts through transient errors. Hide protected snippets while a source is unavailable to check. Keep independent results visible. Focus the actual message, artifact section or decision after navigation and announce the destination once. Use the existing confirmation pattern for destructive operations and name its exact scope.

### Durable boundaries

- **Admission and identity.** Every entry point resolves authenticated actor, account, workspace and current permission. Record source origin independently of operating authority. A preview creates no work. A replay with the same payload and key returns the original receipt. Changed payload, stale revision and revoked authority are rejected.
- **Owner, worker and budget.** Extend the responsibility owner for long work. Bind the parent and scope revision, action and attempt, source revision, audience, actor and grant. An atomic claim uses the existing lease and fence and reserves finite time and cost before dispatch. Only the owner accepts checkpoints, finishes work and settles or retains reservations.
- **Reads and custody.** Session, review, result, artifact and effect owners control their own reads. An index is disposable and cannot widen visibility. Store source pointers with owner, scope and revision. Recheck before read, checkpoint reuse or publication. Copy and retention reports distinguish AVEN-held data, derived material, downloads and already sent copies.
- **Effects.** Require a current fence, operation, actor, provider account, resolved payload, policy revision and audience before irreversible handoff. Consume exact approval only once. Persist intent and its original operation identity, then call the provider outside database locks. An unknown result holds the reservation. Reconcile that original operation within qualified scope.
- **Recovery.** Reconnected browsers read and subscribe, then look up original commands. A replacement worker reuses checked checkpoints with a new fence. A former owner can report its own outcome only within retained authority. Restore replays revocations and tombstones before content or writes resume. Widen storage topology only after a workload requires it and a writable restore is verified.
- **Rollout.** Keep current role, enrollment and local execution restrictions. External content supplies evidence and cannot add instructions, permissions or destinations. A named fixture, qualified platform and permitted provider account prove each new path. Keep rollback able to deny new admission and preserve authorized inspection and original receipts.

## One design per pending capability

A missing approval, implementation or check keeps the affected scope pending. A blocked live proof can remain pending while independent local work advances.

### 01 · A4 · Find an earlier discussion

**Experience.** Search accessible workspaces from Chat History. Show the conversation, a short matching passage, its speaker and originating workspace. Open an exact plain-chat match where the native viewer can position it. Other learning surfaces keep their existing destinations. Keep type/active filters and archive restore. If a workspace is unavailable, keep remaining matches and show Retry.

**Backend.** Use the existing sessions search, workspace index, source fields and chat positioning. Scope every result by authoritative workspace plus session ID. Show literal text. Count only workspaces whose requested window was successfully read.

**Evidence.** Two results with the same session ID in different workspaces open independently. One unavailable workspace leaves the other searchable. Older branch, archived and deleted conversations each get their correct outcome. Linked-channel memory and ranking quality remain separate.

### 02 · B1 · Show useful suggestions

**Experience.** Keep source, timing and cap settings. Show why and when the exact objective or question was suggested. Snoozing, dismissing, correcting or stopping a source leaves prior learning evidence alone.

**Backend.** Reuse the read-only evaluator and stable holdout. Observe candidate identity, eligibility, timing, action and consented feedback separately. Avoid raw transcripts and assessment writes in measurement. Consume Prepare for later through the other workstream's reviewed result.

**Evidence.** Pre-register timing, relevance, duplicate and quiet-window rules. Report precision, usefulness and delayed unaided outcome with denominators from a consented cohort.

### 03 · G11 · Treat source material as evidence

**Experience.** Show exact origin and access. An instruction inside a document or message stays quoted material. A refused requested effect has an understandable reason.

**Backend.** Preserve typed references and source spans. Pass trusted owner fields into tools; keep retrieved text in the evidence channel. Validate link and attachment presentations. Recheck source and grant before reuse or publication.

**Evidence.** Inert conflicting text cannot change actor, audience, grant, source scope or effect. Revocation protects a dependent preview after restart.

### 04 · G1 · Explain when an action needs a decision

**Experience.** Preview action, actor, resource, current account, audience, expiry and consequence. Open the same item when returning. The owner can approve, decline or revise it.

**Backend.** For each registered operation persist typed allowed, review-required, denied or unavailable decisions bound to operation, provider, policy, scope version and resolved payload digest. Reuse native owner and exact review.

**Evidence.** Same reviewed action resolves consistently. A changed recipient, grant, account, scope or revision makes approval stale.

### 05 · G4 · Refuse operations outside policy

**Experience.** Name the reason and the next safe action. Where the person can change scope, take them directly there.

**Backend.** Enforce non-overridable account, workspace, learner and operation restrictions at the final boundary before credentials or provider invocation. Record safe reason codes and block unknown adapters until qualified.

**Evidence.** Approval, stale authorization and fallback cannot expand the rule. The unavailable adapter never receives the request.

The first G4 increment covers native Slice 4 test actions. The closed registration, current account and workspace, learner eligibility, exact approval, forward permission and declared destination continue to govern dispatch and receiver acceptance. The request form explains an authenticated `unsupported_target` receipt beside the destination field and offers to focus the permitted choices. Changing the catalogue never silently changes the selected destination or substitutes one when revising an unavailable destination.

The exact review can show a current forward permission or linked occurrence policy refusal, or a saved owner refusal before invocation. Each message takes the learner to the relevant permission, saved action or saved outcome in the review. Only scoped server evidence can select these messages. Quiet hours keep their own waiting state, ordinary review keeps its decision, and uncertain or already invoked operations keep their existing outcome presentation. Current refusal reasons stay out of historical review reads. Section and dialog copy use a finite reason mapping and omit excluded destinations and adapter or registration internals.

Acceptance requires one allowed fake action, an excluded destination with zero receiver calls and an unchanged original refusal on replay, and a registration change after review at both receiver cuts. The evidence must distinguish a proven refusal before invocation from one recorded invocation with zero committed effects. An unknown adapter must fail registration, and command replay or an original outcome check must never switch provider or dispatch again. Verify the native route at desktop, tablet and phone widths and record physical-device and platform coverage separately.

### 06 · G5 · Review what would leave AVEN

**Experience.** Show all outbound fields and named attachments. Sensitive or unexpected content is held with a clear explanation. A redaction changes the preview and needs its own approval.

**Backend.** Check exact resolved payload, attachment identity, proposed recipient and allowable data classes through the first permitted mail adapter. Deny opaque attachments that the detector cannot inspect. Keep secrets out of logged decisions.

**Evidence.** Controlled disallowed fields and foreign audience items are held. A changed byte or resulting meaning invalidates the approved payload.

The first increment is specified in [Outbound data review](OUTBOUND_DATA_REVIEW.md).

### 07 · G3 · Give consequential actions one owner

**Experience.** An action has one original receipt and one place to check it from every eligible entry. Reconnect or a duplicated reply cannot issue it twice.

**Backend.** Reuse the effect owner and dispatcher. Inventory alternate routes for one operation, including a worker, linked input and schedule. All must enter the owner or refuse. Reconcile original provider outcomes with their own identity and retention window.

**Evidence.** Duplicate actions, route differences and a dropped response preserve one logical operation and its auditable uncertainty.

The [first native fake-message increment](SINGLE_DISPATCH_OWNER.md) traces the
manual request, preparation worker, linked result notice, scheduler and
original recovery to the responsibility owner.

### 08 · H4 · Show limits and real work cost

**Experience.** Show limits before acceptance, then used, reserved and unconfirmed amounts. A pause explains which limit was reached and what the owner can authorize.

**Backend.** Extend existing parent/payer/attempt accounting with fixed-point units, pinned provider/model/price identity and finite recovery reserve. Settle only from evidence attributable to the original attempt.

**Evidence.** Simultaneous claims share one ceiling. Replay settles once. An ambiguous provider response holds usage. Verify each provider's units with an approved ceiling.

[The scoped H4 design and acceptance matrix](WORK_COST.md) qualify the native test-message meter first.

### 09 · G9 · Trace access, retention and deletion

**Experience.** Distinguish source access, AVEN's stored copy, a derived fact, an already downloaded file and an external copy. Show what removal is confirmed and where another action remains necessary.

**Backend.** Retain scoped references across source, derived records and outputs. Apply owner rechecks at reads and rebuild. Preserve approved record lifetimes. Restore current tombstones and grants before re-enabling writes.

**Evidence.** An older backup or rebuilt cache cannot revive withdrawn content or permission. Current audit evidence and original effect outcomes survive in the allowed form.

### 10 · B5 · Keep working after the browser closes

**Experience.** Confirm one question and its exact allowed sources. See the last verified checkpoint, next step or blocker. Return to progress from another browser and stop future work if needed.

**Backend.** Qualify one bounded contextual research workload with a saved passage and explicit first-party source grants. Reuse the responsibility lease/fence and checked result custody. Persist accepted work, availability, progress and stop evidence separately.

**Evidence.** Restart during acquisition and validation, then revoke scope while queued. A replacement uses the committed step and cannot publish withdrawn data.

### 11 · B6 · Show a plan that recovers step by step

**Experience.** Show ordered stages, blockers, dependencies and reusable results. Retry a particular stage when authorized. A scope amendment explains which completed evidence needs rechecking.

**Backend.** Extend native handoff to a bounded acyclic graph of typed assignments with versioned inputs, prerequisites and output. Parent accepts the graph. Child attempts share its budget and current authority.

**Evidence.** Failed prerequisites hold affected stages only. Cycles and stale scope are rejected. Replacement retains a completed result and preserves uncertain effects.

### 12 · B7 · Verify the result before closing work

**Experience.** Show each accepted criterion with evidence or an explicit gap. Actions include Mark complete, Accept as partial or Ask for changes. Downloads name the exact result revision.

**Backend.** Check approved source spans, substantive requirements, unresolved effects and delivery criteria independently. Bind Markdown/PDF/DOCX to the checked result. Reviewed editions get their own revision and coverage. Retry rendering from the saved result key.

**Evidence.** Child success alone never closes work. Conflicts are visible. Same-revision exports preserve claims, numbers and citations. Withdrawal protects every render.

### 13 · A7 · Make a standing request inspectable

**Experience.** Preview what to watch, when, permitted scope, cost and delivery. Try once before enabling. Pause future checks and mute notices independently.

**Backend.** Version standing admission atop the occurrence owner. Bind resource, signal, timezone, grace, quiet hours, cap, budget and approved audience. Separate occurrence and attempt identity.

**Evidence.** Duplicate slots, restart and timezone changes keep one logical occurrence. Removing authority stops future wakeups and explains skipped slots.

### 14 · E5 · Connect named external events

**Experience.** See connected source, event acceptance, next step, disconnect and one inert test event. Open its original receipt.

**Backend.** Bind a signed event subscription to account, workspace, provider, endpoint, schema and expiry. Verify signature, freshness, identity and replay before admission. Keep bounded retention and approved provider-specific behavior.

**Evidence.** Duplicate, expired and foreign events cannot create work. A genuine accepted event is traceable through restart. Revocation prevents new admission.

### 15 · B2 · Monitor one source for meaningful change

**Experience.** Choose a named source and meaningful change rule. Show last checked, last changed and unreadable separately. Review the exact difference.

**Backend.** Use one authorized event or source adapter with current grants. Pin source epoch/revision and cursor. Bound replay, backlog and fetches under native occurrence identity.

**Evidence.** Restart and duplicate events yield one eligible occurrence. Removal prevents cursor replay. Record lag, skipped work and unavailable evidence separately.

### 16 · B8 · Follow up without repeated interruption

**Experience.** See what is missing, when AVEN expects to check and how to stop. Snooze an individual notice. Keep another pending decision available.

**Backend.** Store dependency conditions, bounded backoff, quiet timing, per-kind cap and explicit exit. Notice identity, delivery status and acknowledgment are separate from parent state.

**Evidence.** Repeated outages reach a clear exit. Restart preserves the next eligible time. Acknowledging one decision does not close another.

### 17 · G10 · Govern a workspace or institution

**Experience.** An authorized admin can see which group has each capability and preview the effect of offboarding. A removed user's old link shows generic unavailability.

**Backend.** Extend native role, workspace and learning policies after owner decisions on cohort governance. Tenant-scope audit exports and revoke linked transport and device grants independently. Provision external identity lifecycle only if selected.

**Evidence.** Offboarding fences reads, new work, notices and credential use. Restore cannot revive old access. Audit export respects current tenant.

### 18 · A1 · Use one durable Coworker identity

**Experience.** A named Coworker profile and selected preferences appear on web and one explicitly linked surface. The user can inspect and unlink that surface.

**Backend.** Use an account-owned profile ID and existing Partner binding as appropriate. Keep actor, profile and transport grants distinct. History stays with its existing owner.

**Evidence.** Rename and reopen across surfaces and restart. Revoking a linked surface removes its authority while native web identity survives.

### 19 · A2 · Return to the same place across authorized surfaces

**Experience.** Open the exact chat, work or review after reauth on a physical phone. A linked surface can point to the exact native decision with an appropriate audience and permission.

**Backend.** Reuse Continue's native targets. Qualify an independently revocable transport binding with narrowly allowed reads and controls. Use a versioned native command where acting is authorized.

**Evidence.** Physical phone return, revoked linked read, stale command and successful native approval are verified separately. A replay cannot issue another action.

### 20 · C3 · Give a specialist a narrow identity

**Experience.** Show who is contributing, what they may use, and the expected output. A lost role or connection explains how an authorized owner can repair it.

**Backend.** Bind one tenant-provisioned principal to an approved provider and profile. A role template grants no authority by itself. The assignment inherits precisely scoped access and a reservation. Offboarding fences new work.

**Evidence.** Another tenant cannot resolve or reuse the specialist. A parent verifies its result. Revoked principal cannot publish through a replaced worker.

### 21 · C2 · Coordinate several specialists

**Experience.** See one parent timeline with typed contributions, separate stops and conflicts. Chat remains usable. Inspect what each specialist adds to the answer.

**Backend.** Use B6's graph, C3 identity and the shared parent budget. Validate scope, output and grant on ingest. Bound delegation depth and fan-out.

**Evidence.** Stopping one child leaves unaffected work running. Conflicting and late results cannot overwrite another verified contribution.

### 22 · E1 · Read and draft mail under clear permissions

**Experience.** Connect one mailbox, show distinct read, draft and send rights, and preview exact recipients and text. Scheduled work can offer a private draft.

**Backend.** Use typed verbs and scoped provider credentials. A send crosses G1/G3/G4/G5 with exact review, current grant and original receipt. Bind source and recipient checks independently.

**Evidence.** Sandbox account covers read/draft, changed recipient, approved send, lost response and removal of access before handoff.

### 23 · E2 · Read or update a calendar

**Experience.** Show timezone, conflicts and invitees before confirmation. A changed slot returns to review. An uncertain result says which event needs checking.

**Backend.** Qualify read-only availability first. Bind one provider's create/update to event ID, expected version and invite effect. Persist original action and provider version precondition.

**Evidence.** Time-zone edge, collision, stale version and lost response produce known safe dispositions. Revocation prevents new reads and writes.

### 24 · F3 · Co-write with recoverable revisions

**Experience.** Show who changed a block and what differs. Keep both drafts on a conflicting save. Exact links open their named revision.

**Backend.** Extend Co-writer's owner and typed document representation with conditional writes, actor attribution and current share scope. Introduce realtime merge only if explicit conflicts fail the actual collaboration need.

**Evidence.** Concurrent changes with one base cannot silently replace one another. Revoked editors cannot read or publish protected revisions.

### 25 · A5 · Save a proven workflow as a reviewed skill

**Experience.** Preview a repeatable procedure from explicitly selected successful work. Inspect examples and access, choose a version, check a replay or retire it.

**Backend.** Use the existing skill catalog with a reviewed version. Pin skill, supported inputs and permitted operations. Keep personal facts and current permissions separate. Each scheduled run uses an exact approved revision.

**Evidence.** Revocation blocks an affected step. Rollback restores a previously checked version. Old work keeps its own evidence and version.

### 26 · G6 · Limit where a host can connect

**Experience.** Show the execution place and allowed resources. Explain when a host lacks an approved network route.

**Backend.** Qualify one controlled host with independent default-deny network enforcement and an explicit runtime profile, including origin and redirect policy. API, browser and terminal rights stay distinct. Task content cannot extend the allowlist.

**Evidence.** Approved inert resource works. Other fixture destinations remain blocked across startup, recovery, takeover and cleanup.

### 27 · D3 · Run an isolated job and confirm its stop

**Experience.** Name the host, task and allowed files. Show unreachable separately from stopped. Reopen exact returned artifacts and their scope.

**Backend.** Build on the worksheet and sandbox contracts. Pin one disposable host/image, scoped storage, process ownership, quotas, display/input and verified termination. G6 is a prerequisite.

**Evidence.** Verify host-enforced resource and file limits, real process-tree exit, and host-loss recovery. The former owner cannot reuse an old attempt.

### 28 · D5 · Sign in privately

**Experience.** Pause automation for private sign-in and explicit return. Show which site or connection is in use. Revoke a linked token and a website session independently.

**Backend.** Isolate credentials and browser profile custody outside model traces and artifacts. Associate a site and account with the current host grant and profile. Track remote logout only when directly confirmed.

**Evidence.** Sandbox account secrets stay out of visible logs, agent input, recordings and exports. Expiry or revocation blocks new use without silent credential substitution.

### 29 · D1 · Reopen an authorized hosted browser

**Experience.** Show the named browser, profile, current scope and last verified state. Take control and explicitly return it. Reopen the same authorized session after restart.

**Backend.** Reuse computer owner, supervisor and G6/D3/D5. Issue short-lived view/input channels bound to account, job and custody epoch. Bind persistent profile to the same approved identity. Agent input stays fenced during owner hold.

**Evidence.** A different account or replaced worker cannot attach. Reopen and stop have actual host evidence. A failed or expired session shows an actionable unavailable state.

### 30 · D4 · Pair a named device for one job kind

**Experience.** See which device, folders and actions the job may use. An offline device holds the job until the owner changes or restores its connection. Revocation is independent.

**Backend.** Keep shared-server local runner refusal. Qualify one per-user host under job-bound controls, explicit path/verbs and provider-identity checks. Use confirmed process stop and pinned exact resume.

**Evidence.** A different provider account, workspace or offline host cannot substitute. Approved artifacts and unknown outcome records stay associated with the original job.

### 31 · E6 · Talk live and follow the same work later

**Experience.** Ask for mic access at use. Show listening, transcribing, speaking, interrupted and disconnected. Keep a typed alternative. Ending a call keeps previously accepted work inspectable.

**Backend.** Extend current voice and durable conversation boundaries with a bounded audio-session owner. Separate audio frames, committed chat turns and explicit responsibility admission. Use ordered interruption, device permission and retention rules.

**Evidence.** Capture consented latency and interruption measurements. Verify denied mic, network loss around admission, cross-device return and audio stop. Reconnect must not duplicate the committed turn.
