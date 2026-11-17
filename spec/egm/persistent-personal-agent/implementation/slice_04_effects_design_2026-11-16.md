# Slice 4 design: exact-action test effects and trusted handoff

Date: 2026-11-16. Branch `work`; source baseline `a4b251ec219007761625c95c3637a6c02c01b559`. **Revision 2, independently re-reviewed and ready for implementation.** Candidate 1 required changes (0 Critical, 4 Important); all four are closed in written revision 2. See the [design review record](slice_04_design_review_2026-11-16.md) for exact reviewed hashes and limited post-review metadata/guard amendments. The [owner selected S4-D1–D3](slice_04_owner_decisions_2026-11-16.md). This candidate is not an independent-review verdict, a production qualification or a live-provider activation. Critical/Important review findings must be resolved before implementation.

Inputs: [N4 investigation](slice_04_investigation_2026-11-16.md), [N3 results](slice_03_results.md), D01–D14 and follow-ups, current owning service/HTTP/worker/web contracts, the November 13 capability synthesis and existing failure catalogue. The owner authorizes this work on Windows and defers Linux-only qualification.

## 1. Scope and explicit exclusions

N4 connects an existing tracking-only parent to a canonical intent, bounded separate preparation, immutable exact action, human decision, one trusted dispatch, durable provider facts, bounded reconciliation and one selected-parent user view. The only receiver is a deterministic fake with provider-neutral `message.send` and `document.update` contracts. No real recipient, document service, provider credential, browser computer, arbitrary tool JSON, planner adoption, N5 research or N6–N9 capability is activated.

The parent still reports `waiting / execution_unavailable`, and `execution_supported=false`. New capability/read DTOs say **test exercise** explicitly. A fake effect never marks its parent successful or running. Legacy ordinary chat/tools remain outside AVEN responsibility execution and acquire no N4 approval or worker access; no N4 route delegates to their real provider clients.

Azure testing is a separate owner-authorized diagnostic after implementation: at most one synthetic model request, no automatic retries, no private user input and no product provider registration. It cannot replace fake authority/fault tests or qualify real costs. Those settings were absent from the initial visible request/current Azure-named environment. The owner later authorized the primary checkout `.env`, where relevant Azure setting names were found without echoing/copying values; no unrelated secret store is searched.

## 2. One authority and additive evolution

The existing owner thread, lifetime lock, `CONTROL`/G, native access port, SQLite connection and transaction domain remain authoritative. No worker/provider/HTTP handler gets database access. New effect SQL is a private component of `SQLiteLedger`, not another connection, transaction owner, queue authority or budget service. The dispatcher receives immutable handoff data, never SQL capabilities.

Level 4 is selected only when a valid owner-only effects file extends the existing marker/registration/accounting bindings. It adds DDL/anchors; levels 1–3 retain their exact DDL hashes and runtime defaults. A lower-level retained home cannot be upgraded by adding the file. The owner-lock tail adds the new 64-byte digest; existing tail mappings remain byte-identical. File changes/missing bindings refuse operations instead of silently changing authority.

The effects binding pins profile/store identity, accounting digest, fake receiver identity/key fingerprint, operation catalogue, finite bounds, five-minute approval TTL and payer recovery partition. The receiver receipt key is private, distinct from worker secrets and native-user tokens. Validation/errors never echo it. Default/off mode creates no new store, provider, thread or background work.

## 3. Logical records and ownership

| Record | Purpose / authority |
| --- | --- |
| Named test permission | Human-issued, one parent/current scope, native account/workspace, explicit operations/targets/audiences, expiry and retained recovery terms. References the existing allowance; issuing a new permission cannot refill it. |
| Effect intent | Canonical occurrence identity minted by the owner for an authenticated user request, before a worker runs. Survives replacement/replay. A new intended occurrence needs an explicit new human request. |
| Preparation attempt | Bounded worker holder/instance/fence/lease and original resource reservation for an intent generation. No external effect or approval authority. |
| Prepared action version | Immutable typed canonical payload, digest, provenance and exact target/preconditions, atomically adopted from the current preparer. Owned by the parent after adoption. |
| Approval/review | Intended approver, account/workspace, action/digest/version, permission version, surface/context, expiry and deliberate decision. Its state is separate from execution. |
| Dispatch attempt | One local admission, approval consumption, reservation, current owner incarnation/fence and stable provider operation/idempotency identity. At most one dispatch admission per action version/occurrence. |
| Provider evidence | Immutable authenticated facts about that original operation: acceptance, completion, stop, outcome and usage evidence. Not permission to perform another effect. |
| Reconciliation | One bounded read-only query about the original operation, with its own command identity/charge and outcome. No resend. |
| Charges/audit/command dispositions | Attributed reservation/consumption/unknown/release facts, immutable event history and replayable original outcomes in the same canonical ledger. No duplicate allowance. |

Intent generations allow an unsent proposal to be revised; old action versions and decisions remain inspectable and invalidated. Once an occurrence is dispatch-admitted, editing it cannot turn it into another send. A new equivalent action requires a new explicit occurrence and approval; an unresolved original is displayed and is never an automatic retry. Duplicate preparation/request identities attach to the original intent/action and cannot create another approval occurrence.

## 4. Typed payload and identity

`message.send` contains one declared recipient/target, audience, subject and full body. `document.update` contains one declared document target, its expected version and complete replacement content. Common server-bound fields identify schema/operation/provider catalogue version, account/workspace, parent/store epoch, scope version, permission/version and target/audience. Control/record versions bind the current review and handoff; a pause/resume need not rewrite unchanged consequence-bearing content, but always invalidates the old decision/context. Unknown kinds/keys, unsupported targets/providers, unsafe numbers, duplicate keys, non-finite values and oversized bodies are refused.

The owner derives account/payer/permission associations from trusted rows; workers cannot choose them. User input cannot specify paths, arbitrary URLs, provider clients, credentials, dispatch IDs or a fake failure mode. The fake receiver resolves its declared target catalogue under the bound account and writes only its owned test journal.

Canonical identity uses the validated typed model with explicit defaults, UTF-8, sorted keys, compact separators and no non-finite values, then SHA-256. Consequence-bearing text is not trimmed, case-folded or silently rewritten. Field insertion order does not affect identity. A security-relevant field change changes the digest. Volatile owner incarnation and observation timestamps are not part of stable payload identity; current authority/fences are checked separately. The stored canonical bytes are the displayed and handed-off bytes.

Full canonical payload is at most the existing 16,384-byte checkpoint bound; transport uses the existing 32,768-byte body bound. Meaningful content is never truncated in the approval view. Intent/action version and command identity are distinct from payload digest: identical text does not itself authorize a second occurrence.

## 5. Bounded preparation and owner adoption

N3 planning rows are frozen to `synthetic_plan`, `not_dispatched`, four old commands and planning-attempt FKs. They are not relabelled as effect preparation. Add a narrow preparation lifecycle; the canonical intent is its assignment. No general scheduler or preparation checkpoint engine is introduced.

The signed preparation namespace reuses registration, current worker instances and authentication/sequence protections while preserving the old handoff namespace and protocol 1.0/1.1 bytes. Its closed operations are discover, claim, propose, release and original-result lookup. There is **no worker approve, grant, dispatch, provider, budget-refund or arbitrary-tool operation**.

At claim: check current native account, permission, parent/scope/control, current worker/instance, lease/fence, one open preparation and combined resource capacity. Reserve before releasing bounded input. The deterministic preparer produces one of the two supported typed drafts; no model/provider call occurs. Proposal replay/conflict is checked before new writes.

At a valid proposal: recheck holder/instance/fence/lease/current authority, validate complete payload and intent envelope, atomically adopt the immutable action/review, settle preparation and its final report, close its attempt, write its receipt and drop the lease after commit. Human review then needs no live preparer. A stale worker still authenticated under its own key cannot alter the adopted action or the successor's state. A replacement retains the same canonical intent/generation and cannot mint another occurrence through a new command or digest.

Use a separate preparation `LeaseTable` owned by the same owner. Startup/sweep handles stranded committed claims without an in-memory lease, controls and definite native denial. Owner closure holds unreported fixture use conservatively; original live-holder late reporting follows the N3 principle, never after owner restart/re-hello. Preparation slots may be freed on effective owner fencing only because this kind cannot act outside the owner. Provider slots use the stricter rule below.

## 6. Review and approval contract

The qualified initial surface is the authenticated native responsibility HTTP presentation/decision contract rendered by desktop/responsive web. It is not a claim that HTTP headers prove browser software, or that CLI/SDK/chat/voice/channel adapters have independently qualified approval capabilities.

The read returns the complete owned action and a short-lived server-authenticated review context bound to current native actor/token-session hash, workspace, store epoch, owner incarnation, parent/scope/control, action/digest/version, review revision, permission version and expiry. A server-only ephemeral review signing key is distinct from receiver credentials. Reads compute this context without database writes. Restart/credential/context changes require a fresh read; no input assertion of surface or actor can mint authority.

The decision command names the exact review/action/digest/current versions and the returned context. Native token and source permissions are revalidated under G. A stale/wrong actor, account, audience, surface/context, payload, permission, control, version or expiry is refused before consumption. Decision history never stores raw native tokens or provider secrets. Approved actions expire after five minutes, bounded by permission/profile expiry.

Reject ends that review without dispatch. Cancel/revision withdraw unsent actions and invalidate stale decisions; pause blocks new handoffs and requires a fresh current review after resume. An explicit renewal of an expired review is a new approval record, not reuse of an old decision or a budget refill. No standing grant substitutes for exact-action approval in N4.

Approval makes the action eligible for automatic owner dispatch. A bounded canonical ready scan, not an ephemeral notification, discovers it. Ordinary controls retain queue priority over newly started forward work; the final ordering is whichever operation actually enters the canonical guard, not request-arrival guesses. Original outcomes remain recoverable if a command response is lost.

## 7. D06 final handoff

The single trusted dispatcher is colocated with the canonical owner and callable only on its lifetime thread while that owner holds G. It cannot be reached through worker/model/public provider endpoints. Its one-use in-memory handoff capability is minted only for a positively committed admission and cannot survive a restart or authorize a different action.

1. Enter G; freshly recheck current profile, native account/workspace, permission/recovery classification, parent state/versions, current owner/attempt fence, exact action/target preconditions, approval/surface/expiry, receiver eligibility and combined resource limits.
2. In one `BEGIN IMMEDIATE`: reject/replay before new mutation; consume approval once; insert the immutable original dispatch identity and reservation; append its disposition/audit facts. Unique action/approval/operation identities prevent a second consumer or pass from admitting it again.
3. Commit and end the database transaction/context. Ambiguous commit does **not** authorize a call; resolve/recover conservatively.
4. Still under G, recheck time-dependent expiry/current context and perform the short synchronous receiver acceptance step with the exact bound payload/capability. Assert no SQLite transaction is open. This step is the fake receiver's irreversible handoff, not a bearer ticket for an unchecked later caller.
5. Release G before awaiting completion, simulated delays, lookup or response delivery. Canonical result/evidence writes re-enter the owner normally. No network/provider wait holds a SQLite transaction; no completion wait holds G.

If an invalidating control commits first, provider invocation/effect counts remain zero and no dispatch is admitted. If handoff wins, the earlier operation may complete after the later control; the UI never says it was undone. A post-admission local refusal before calling the receiver records positive no-handoff evidence when possible; otherwise durable admission remains conservatively uncertain. Consumption is never rewritten as “sent”, or reused on a fresh action. No promise of atomic database + external-provider commit is made.

## 8. Receiver, idempotency and evidence

The default receiver is deterministic and makes no network call. Its provider-neutral port has bounded acceptance, completion, lookup and authenticated evidence validation. It owns a separate **test receiver journal** of invocation/acceptance/target-state facts, never responsibility, approval, queue or allowance authority. This is the stand-in for external provider state, not a worker database or a second canonical ledger.

The journal binds a stable receiver identity to the effects configuration. Retained missing/corrupt/foreign journal state is unavailable, never silently recreated as an empty history. Fresh initialization follows the existing fresh/pending protocol with matching identities. A receiver unavailable after initialization blocks new effects/lookup but leaves canonical inspection available. Recovery/backup/restore and hostile privileged replacement of both stores are not qualified by this evaluation.

Every invocation, including duplicate invocation, is counted independently from the number of effects. Stable idempotency identity returns the original accepted operation without another mutation. Messages/documents mutate only declared fake targets; document preconditions are checked by the receiver as well. No provider adapter grants approval or chooses who pays.

The harness controls deterministic success/rejection, pre/post-accept timeout, lost result, delayed/duplicate/conflicting receipts, absent/unavailable lookup, provider failure, persistence failure and restart barriers. These controls cannot be selected by a worker/model payload. Timeout or absent lookup alone always means unknown. A qualified positive rejection/stop/result is stronger evidence; receipt authentication alone does not make malformed/inconsistent claims valid.

Evidence binds provider/store/operation/action/digest/attempt/target identities and is authenticated with the receiver-specific key. Duplicate identical facts have no second settlement; altered duplicate IDs or conflicting qualified facts are retained as bounded conflict evidence, not silently overwritten. Conflicting outcome evidence yields explicit unresolved conflict/unknown and no automatic resend. Usage certainty is separate; invalid/unqualified usage cannot release reservations. Conservative exposure/known consumption never decreases without the required evidence, and an attributed overrun/anomaly stops new parent spending rather than clipping reports to fit a ceiling.

## 9. Unknowns, recovery and controls

Durable admission is exactly-once local admission, not proof that the receiver was called or succeeded. A restart with admission but no qualified result becomes unknown before any replacement dispatch can run. An approved/unconsumed action may be rediscovered only with its live original-session witness; restart/lost witness requires fresh review as specified below. A consumed/admitted occurrence is never forwarded again because a lease, response or in-memory handle disappeared.

Reconciliation queries only the original provider operation/idempotency identity. It has its own idempotent command/reservation and one in-flight lookup limit; duplicate requests recover the original disposition instead of querying again. Lookup may confirm success/failure, show still-running/unknown, return no evidence or fail itself. None of the latter authorizes resend or zero consumption. Positive stop/usage evidence settles/releases only the original charge. Late facts never reopen the parent or transfer authority/cost to a replacement.

Forward permission withdrawal, pause/cancel/revision do not undo earlier handoff. Retained read-only recovery is limited to original operations, explicit recovery expiry, current native account access and remaining protected resources. Loss of account access or retained permission stops new queries. Authenticated passive evidence can be attributed to the original admitted operation without granting a new effect; public read access still requires current native scope. Existing evaluation/inspection time limits remain explicit; no indefinite cleanup or retention promise is added.

## 10. One combined N3/N4 accounting model

Do not widen the old planning-reservation FK or grant CHECK. Add attributed effect/preparation/recovery charges inside the **same** database and derive combined exposure against the existing `parent_allowances` and pinned `accounting_payers`. New partition pins restrict those existing totals; they are not extra credit or another budget authority.

| Limit / charge | N4 rule |
| --- | --- |
| Parent attempts / bytes / fixture units | Existing 4 / 1,048,576 / 40 total, eight protected; no revision or permission refill |
| Payer fixture units / slots | Existing 48 total / one forward execution slot, with eight protected and 40 forward at level 4 |
| Preparation worst case | One deterministic workstep and one ≤16,384-byte proposal: 1 attempt / 16,384 bytes / 1 fixture unit / one fenced preparation slot; reserve before work |
| Dispatch worst case | Existing N3 per-attempt 1 attempt / 278,528 bytes / 16 fixture units / one provider execution slot; reserve before handoff |
| Canonical intent content | Bounded UTF-8 content bytes charged when retained; no unmetered payload backlog |
| Fake receiver actual use | Deterministic fixture use, recorded separately from effect success/failure; no dollars/tokens |
| Original-operation lookup | One fixture unit per bounded query from recovery; byte exposure also fits the same byte total; no new forward attempt identity/allowance |
| Lookup concurrency | One owner-controlled lookup at a time; continuation of its original operation, not a second forward execution slot. This does not qualify future provider connection/uptime limits. |

For parent and payer: forward fixture exposure ≤ total − protected; recovery exposure ≤ protected; combined actual/reserved/unknown exposure ≤ total, apart from explicitly attributed recorded overruns. Attempts and bytes also include N4 charges. Preparation fencing may free its slot; a possibly running provider attempt retains its slot until qualified stop/completion evidence, not on lease expiry/cancel/restart. A lookup does not need to acquire a second forward slot held by the very operation it is inspecting.

Update **every** level 4 admission: old planning claim, discovery SQL before LIMIT, new preparation, dispatch and recovery. New cross-table conservation triggers/views supplement unchanged old DDL; the level 4 verifier recomputes combined facts, partitions, ownership, one-time consumption, original attribution, authenticated evidence and all counted storage. Ordinary writes remain bounded; essential bounded receipts/settlement are counted and preserve the N3 evidence-cap principle. Physical storage/transaction limits still apply.

Forward calculations use forward exposure; recovery spending cannot be double-counted as both spent and still protected. Reads disclose only the caller's parent, with the permitted shared-contention fact and no payer ID/balance/other work. Level 3 accounting responses stay byte-compatible; level 4 gets a versioned combined accounting view with explicit coverage, planning/test-action attribution and remaining protected recovery. Resource amounts use exact decimal representation where 64-bit aggregates would exceed JavaScript's safe integers. Old v1.0 clients are not silently fed rounded totals.

## 11. Data/component boundaries

Add bounded STRICT tables/indexes/triggers for binding/partition pins, permissions, intents/generations, preparation attempts, immutable action versions, approval decisions/consumption, dispatch attempts, lookup attempts, charges/evidence/audit and original command receipts. Each row has the canonical account/workspace/parent and applicable original identity; immutable payloads never update in place. Exact table inventory and source interfaces are fixed in the file-level plan before coding.

Pure effect values/decisions own no storage/network/clock. The private schema/store/accounting helpers use the existing ledger's connection, owner assertion and transaction, never open/commit independently. Owner effect job/lifecycle helpers compose the existing owner; the trusted dispatcher owns only the final handoff. The fake receiver has no native actor or ledger capability. Workers import only the existing permitted worker boundary and stdlib. HTTP remains an adapter; the browser has no receiver credential.

Public additions are effect capability/read, scoped command/original-disposition and versioned combined-accounting contracts. Existing responsibility commands/receipts/SSE states remain unchanged. Effect reads carry parent cuts and a monotonic subordinate revision; GET never dispatches, queries the provider, settles or writes expiry. The private preparation protocol is not exported in OpenAPI.

## 12. User flow and localization

Extend the existing selected responsibility detail with a lazy test-action section. A contextual named permission permits bounded preparation; a typed test intent starts the deterministic preparer. Show exact account/target/audience/subject/body or document/version/content; approve-and-run, reject, expiry, invalidation, stop-new-actions, unknown/conflict and original-operation outcome check have distinct explanations. No extra dashboard or general-purpose grant manager.

The same page distinguishes human approval, local admission, receiver progress where evidenced, confirmed test success/failure and unresolved uncertainty. Cancel is never labelled reversal. An old page cannot act without current server review/context checks. Payload is rendered as inert complete text, not external media/HTML/tool execution. Errors use useful product language rather than workers, fences, leases or queues. Detailed audit remains scoped and meaningful.

Use existing shared controls, focus management, alerts, responsive layout and lazy six-locale bundles. Do not load the effect reader/strings through the sidebar API. Preserve every unchanged route budget, especially `/co-writer` 320 KB. Windows browser evidence covers desktop and Pixel 7 emulation; hardware/native/mobile/other-channel parity is not inferred.

## 13. Failure fixtures and verification

The file plan maps each identified N4 case to an actual test/result, including existing FX-DUP/STL/CPR/CPO/KIL/RCP/UNK/SFX rows. Few deep tests can group the essential permutations while reporting each scenario individually.

- Canonical identity/typed bounds; changed payload/target/account/audience/precondition; unsupported type/provider.
- Current preparation holder/fence and lost replies; adoption survives preparer departure; new occurrence versus replay/replacement.
- Human presentation/context; wrong actor/account/surface; expired/revoked/changed decisions; two consumers/dispatch passes and original-result recovery.
- Real guard races: invalidation commits before final handoff yields zero invocations/effects; handoff first may finish later. Never count a busy/refused control as accepted.
- No open SQLite transaction/provider completion wait under G; direct worker/provider access denied.
- Every deterministic provider scenario from mandate §9, with separate invocation/effect counts and no external network.
- Admission/acceptance/result-persistence/reconciliation crash cuts; restart/new incarnation and old callbacks; no blind resend.
- Combined planning/effect/recovery reservation races, payer partition, unknown spend, stop proof, exhaustion and late settlement once; unchanged level 1–3 hashes/behavior.
- Public scope isolation, malformed/oversized/forged/replayed evidence and commands; old UI/context cannot authorize a new effect.
- Real Windows owner/preparer processes with sanitized OS-required environment, confirmed process-tree termination/cleanup and retained journal; Linux-only SIGKILL/unprivileged containment remains deferred.
- Browser approval → lost result/unknown → original lookup → confirmed outcome, plus control/changed-action cases on desktop/Pixel 7. N3's failed companion gate remains explicit unless independently resolved; it is not relabelled passed.

All gates use external temporary `DEEPTUTOR_HOME`, one heavy workload at a time, with two Vitest workers/appropriate Node heap on this 8 GB host. Required full frontend checks include build and unchanged budgets. Final results distinguish controller, implementer, independent reviewer, environment qualification and owner policy. Fresh independent implementation review follows final code, and load-bearing findings are fixed/re-verified.

## 14. Qualification and delivery

Candidate 1 was independently challenged (0 Critical, 4 Important); the written revision 2/design plan was re-reviewed with 0 Critical/Important findings remaining. No N4 source has been implemented. The complete plan/inventory and fixture mapping must be reconciled with the design review before implementation. Windows is the current execution environment, not a promise of hostile-worker OS isolation or all-platform qualification. Native fake-process evidence and deferred Linux evidence are reported separately.

Logical commits and normal push stay on `work`, with branch/diff/untracked/secret/artifact checks before each commit and fetch before push. Never commit extracted private evidence or keys, force-push, reset user work or broaden N4 into N5. Results/ledger/handoff must identify the exact next entry point and residuals. Real planner adoption, real provider/model costs, production dispatch, backup/restore/migration and N5–N9 remain outside this slice.


## 15. Revision 2: exact correction of the independent findings

The independent candidate-1 report is retained privately at `.superpowers/sdd/slice_04_effects/design-review/final-review.md`. The following rules supersede any looser earlier wording in this candidate. They are engineering corrections within the three owner-selected policies, not an expansion of standing authority.

### I1 — Live original-session authority, without durable raw tokens

An approval cannot automatically dispatch using token-free `NativeAccess.current_account` alone. Retain the approving **ActorProof in owner RAM only**, indexed by the committed approval/context identity, at most the existing queue limits (32 total / four per UID). Its token remains SecretStr/excluded from repr/serialization/logs. Reserve that memory slot before recording an approval that promises automatic execution; full capacity refuses/defers before approval/admission.

At final pre-admission **and** immediately before acceptance, revalidate `NativeAccess.current(original_proof, write=True)` under G. Bind the acceptance deadline to the minimum of approval/review, permission, profile and the original JWT expiry captured from the trusted authenticated claims. Current role/username/native scope and token validity must still match. Expiry is checked after any delay/fault barrier and immediately at acceptance; no cached native scope substitutes for this.

Delete the witness on consumption, invalidation, revocation, expiry or shutdown. Browser closure alone does not delete it. Owner restart/lost witness canonically invalidates approved-but-unconsumed reviews as **needs_fresh_review** before ready discovery. A fresh native read/explicit approval supplies a new witness for the same unsent occurrence; no raw JWT is persisted, no duplicate intent/preparation is minted and no resource allowance refills. Original consumed/admitted operations never get a fresh send from reauthentication; only their bounded retained recovery applies.

### I2 — Evidence dimensions, re-exposure and quarantine

Maintain separate effect-outcome, usage and stop evidence states. Identical authenticated receipt/body replay is a no-op. A malformed/forged/unbound fact cannot change any state. Conflicting qualified success/failure facts make the outcome explicitly conflicted/unknown, without automatically invalidating an otherwise uncontradicted usage/stop dimension.

If **final usage qualification** is contradicted, confirmed consumption never decreases: retain at least the highest qualified consumption, restore at least the original remaining worst-case exposure as uncertain, and record all conflicting evidence. If **stop qualification** is contradicted, restore the original execution-slot exposure. Neither a previous terminal label nor a settled-row flag can suppress these conservative facts.

Insert an immutable, attributed **qualification-loss incident before re-exposure** in the same canonical transaction. Its credit records exactly the restored fixture/byte/slot exposure (and any real reported overrun), not a reusable spending allowance. Combined guards permit this bounded evidentiary restoration even when another parent used the previously released capacity, so evidence cannot roll back merely to keep an apparent cap. The actual combined total can now be over its limit; disclose that truth and retain the incident, rather than clipping it.

Quarantine the affected payer for **all new forward admissions, including old planning claims/discovery**, and quarantine the affected provider binding for new automatic calls. Already admitted completion/evidence remains recordable. No automatic clearing, refund, retry or requalification is implemented. Current N4 can remain unresolved; future explicit operator reconciliation/qualification is required. All incident/restored totals are recomputed from immutable original charges/evidence by the level 4 verifier. Essential bounded evidence/settlement remains counted, not refused by unrelated handoff caps; hard storage faults remain honestly unavailable.

### I3 — Nonblocking owner, finite ready passes and reserved result ingress

The owner lifetime thread **never calls a completion wait, sleeps for a provider result or performs a blocking lookup**. After guarded acceptance, only an immutable original-operation completion handle goes to a bounded off-owner waiter. Waiters have no ledger/native actor capability; they return authenticated bounded facts through reserved owner ingress. They never originate another handoff.

Reserve a completion runner/ingress slot **before admission**, using the existing registered-workers bound (two in the accepted fixture); reserve one separate lookup runner/ingress slot before a query. A full pool defers/refuses before approval consumption or acceptance. There is at most one result per outstanding handle; duplicate ingress is coalesced and then deduplicated durably. Reserved result ingress cannot be displaced by unrelated user/worker queue saturation. No unbounded thread, callback queue or executor submission is introduced.

Owner scheduling serves due invalidating user/source operations first, then one reserved result/maintenance item, then at most one forward ready admission per pass at the existing 500 ms discovery floor. Ready discovery is canonical SQL, not RAM authority. Work is never preclaimed as an unbounded batch. The normal user queue deadlines still apply; a busy/refused control is not an accepted invalidation. The G linearization decides races, not request timestamps. Timeouts/unavailability of off-owner work preserve unknown state and original reservations.

### I4 — Joint initialization and atomic receiver facts

The receiver journal header binds canonical `store_epoch`, receiver identity, effects binding digest and receiver-key fingerprint. A level 4 receiver-state anchor in the canonical DB records joint initialization. Do **not publish the owner ready** until both anchors are durably created/verified. For pending initialization, only matching identities with no previously admitted effect can complete; a foreign/corrupt/partial anchor refuses completion. The existing canonical directory sidecar allowlist remains unchanged; a separately qualified derived `aven-effects` sibling directory owns only the fixed config/journal files, rejecting links/unsupported paths under the existing platform qualification limits.

After ready, a missing/corrupt/foreign journal is never recreated as empty. Receiver eligibility becomes unavailable, new handoff/query stops, and canonical responsibility/history/unknown inspection remains available where the canonical store itself is sound. A fresh/pending creation can only happen before any accepted effect; read-only and retained starts cannot initialize a new receiver history.

Acquire the receiver's local acceptance readiness/mutex **nonblocking or with an explicit zero-wait bound under G, before consuming approval/admitting dispatch**. Reserve its finite append capacity then. No provider method executes inside a SQLite transaction; holding the already-acquired local readiness reservation is not an external call. Full/busy readiness defers before admission. Release it on every commit/refusal/error path. Completion/lookup journal sections are bounded and never sleep or call back into canonical owner work while holding the receiver mutex.

All delay/fault barriers occur before the final trusted validator. Once the readiness reservation is held and the DB transaction has ended, a one-use trusted permit runs the original-session/time/context check **at the receiver acceptance linearization**, then the exact immutable operation is accepted. The receiver does not decide user authority; it consumes a dispatcher-owned permit and cannot mint one. No unlocked wait or await intervenes between that final check and acceptance. Waiting for completion is outside G and outside the receiver mutex.

One atomic durable receiver acceptance record commits the operation/idempotency identity, target CAS/precondition, complete mutation/new version and the corresponding accepted evidence. Target state is derived from verified committed journal facts; a saved success cannot outlive a separate uncommitted mutation. Completion facts append only to that original accepted operation. Torn/corrupt records make lookup unavailable/unknown, never negative evidence. Backup/restore/prefix rollback and hostile privileged replacement remain unqualified, consistent with D14.

Count canonical **possible invocation attempts** separately from **durably observed receiver invocations** and **committed effects**. Every possible call has a durable canonical admission first. A process can enter the receiver and crash before its first invocation append; therefore journal invocation count zero does **not** prove zero call, zero spend or safe resend. Tests use controlled barriers for ground-truth assertions and the canonical UI remains unknown without qualified evidence. Idempotent duplicate invocations are counted separately from the one committed effect.

### Additional precise accounting/presentation rules

Preparation's one-unit / 16 KiB bound is derived from one deterministic proposal with no model/provider call, not a new parent ceiling. Retained intent/action/receipt content is charged without an unmetered backlog; the file plan proves which canonical and fake-receiver bytes each reservation covers. Dispatch retains the existing conservative 16-unit / 278,528-byte reservation; queries reserve one recovery unit and bounded bytes. Unknown external bytes cannot be falsely described as exact owner-observed zero: level 4 tracks their reserved/uncertain exposure explicitly, while unchanged N3 canonical checkpoint bytes remain owner-observed.

The versioned level 4 combined accounting view identifies planning, preparation, effect and recovery attribution and uses exact decimal resource amounts for 64-bit totals. It does not feed old v1.0 validators rounded JSON numbers. Protection remaining is the unspent/unheld recovery partition; it is not added again on top of already spent recovery units. Legacy views/old DDL remain unchanged below level 4.


## 16. Concrete implementation clarifications for the file plan

- Add `NativeAccess.current_approval(proof, write=True)` as an opt-in private authority port. The real native adapter reuses the existing full `current` checks and verifies/extracts the original JWT expiry/token-session hash under G. The owner does not trust an expiry supplied by a request body or use `current_account` as a fallback. Old ports/levels never call it; a level 4 port lacking it cannot qualify approval. Raw ActorProof never persists. This is an additive application/access contract, not another authentication authority.
- Pending review TTL starts at its canonical creation (or explicit native renewal); GET does not extend it. At decision/handoff, effective expiry is additionally clipped by the verified original session, permission and profile. Control versions bind review/handoff rather than changing consequence-bearing text; scope/permission changes require a new current action/review binding. Monotonic witness duration also prevents an in-process backward wall-clock change from extending a five-minute witness; stable host time remains an evaluation assumption across restart.
- Creating a typed test intent is an explicit human permission/request transaction: the request must accept named bounded preparation for this one occurrence/operation/target/audience. It creates the matching narrow permission and canonical intent together, not a general grant manager. No worker can issue or widen it. Preparation/adoption/renewal/lookup cannot create another occurrence through changed client IDs.
- Outcome-only conflict quarantines new automatic calls through the affected receiver binding; it does not invent a usage/stop contradiction. Payer-wide planning/preparation/dispatch quarantine is mandatory when usage/stop release loses qualification or a bound breach makes shared exposure unsound. Already admitted evidence remains writable and the actual over-limit liability is explicit. No N4 automatic unquarantine exists.
- The owner runtime uses bounded priority ingress: accepted invalidating native controls first; one reserved authenticated result/maintenance item; ordinary queued jobs; then at most one due forward pass at the 500 ms floor when queued work does not precede it. Coalesced wakeups never create authority or an unbounded queue. The two completion slots/one lookup slot and their result-ingress capacity are reserved before SQL admission. Shutdown stops new handoffs, signals bounded waiters without claiming provider stop, drains/reaps owned work and retains the native lifetime if thread/connection shutdown is unconfirmed.
- The fake receiver readiness reservation includes its mutex and enough local journal capacity for the admitted operation's bounded facts, acquired without waiting before the canonical transaction. Journal methods do not execute during that transaction. After COMMIT, final native/time validation runs at immutable acceptance while readiness is held, with no intervening delay; the receiver cannot mint the trusted permit. Completion/lookup mutex sections contain no waits or reverse canonical writes.
- Encoded journal framing/metadata and allowed evidence counts are bounded. Dispatch's existing 278,528-byte reservation covers its canonical outcome plus bounded invocation/mutation/completion facts (a 32 KiB mutation frame, 4 KiB invocation, 4 KiB completion, at most sixteen 4 KiB fact frames and 4 KiB canonical result total at most 110,592 bytes, below the reserved bound). A lookup's 16 KiB byte reservation covers at most four 4 KiB query/result/fact frames. Intent input and adopted canonical action copies are charged at their actual bounded sizes separately. A fact is attributed once to its original charge; query facts are not also charged to dispatch. External/receiver bytes not yet evidenced keep conservative exposure. Unexpected qualified bound violations are recorded as incidents rather than clipped. This meters the defined test workload, not arbitrary physical/transport cost classes.
- The exact [file plan](slice_04_effects_plan_2026-11-16.md) and [inventory](slice_04_file_inventory.json) travel with this revision. Any necessary amendment is explicit before its source edit. Levels 1–3 code paths and all old hashes/traffic remain regression obligations.

## 17. Bounded implementation clarifications — 2026-11-16

The owner-selected architecture, costs and approval matrix remain revision 2. The controller records these concrete details for final implementation review:

- Read-only original lookup also reserves local readiness and its runner/result slot before the canonical query reservation. After COMMIT the same G covers current retained permission/deadline/native account validation and the finite receiver query acceptance; only waiting for its result runs off-owner. Completion runners have no owner callback or native-job queue capability. The existing 500 ms owner pass polls their reserved result ingress.
- Canonical capacity refusals (`approval_capacity`, `lookup_busy`, `receiver_unavailable`) are stored through a private deny-only owner-refusal parameter, after immutable command replay checking and without approval consumption. Capacity becoming available cannot reinterpret the original command as consent.
- Exact known fake workload bytes include the bounded request, invocation and atomic mutation records, completion transport and canonical fact copy. The receiver solves the byte-count field's bounded encoding fixed point before its one atomic accepted append; unknown bytes remain conservative. Query framing stays attributed to the original lookup charge separately.
- The new worker reverse-import restrictions are enforced by the existing architecture checker and narrow failing fixtures, owned as J108/J109. Existing worker/SQLite/executor rules remain unchanged.
- The selected frontend review and outcome live in one `EffectReview.tsx`; `combinedAccountingModel.ts` remains separate from the unchanged v1.0 parser. Explicit local validation, scoped opaque-ID recovery and test fixture paths are added to the inventory. These are component/file organization choices, not new user authority or product capabilities.

The independent final implementation review must examine these actual paths and behavior; the earlier design review alone is not implementation evidence.

### Corrected frozen-source details and open review

These engineering clarifications preserve S4-D1–D3 and supersede looser earlier implementation wording. The current service has 23 modules; fresh-only schema level 4 is pinned to `e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17`. Levels 1–3 retain their previous DDL/traffic/semantics. This record describes implemented source, not a final qualification or review verdict.

- Original ActorProof stays in RAM (32 total/four per UID), independently clamped to a monotonic 300-second lifetime even after an in-process wall-clock rollback. Committed canonical invalidations immediately purge non-live witnesses. Receiver and worker keys are distinct. Private hashes do not substitute for the original current session.
- Before admission and at actual acceptance, the owner re-reads qualified profile, UID membership, ready initialization and registration/accounting/effects bindings, then performs the complete native current-session checks. The accepted mutation's final permit is inside write entry after invocation fsync, framing, file checks and every private barrier. Lost authority after invocation records failed one-call/zero-effect evidence with final fixture use one; it never becomes a local zero-call proof.
- Two completion runners/one lookup runner reserve finite readiness and ingress before consumption. Invalidating controls precede at most one reserved result, then ordinary jobs; a due 500 ms forward pass runs only once ordinary queued work is empty. Control wakeups coalesce to one marker. Detached handles expose no native-job callback. Shutdown joins bounded runners and drains their maximum three reserved results before releasing lifetime ownership.
- Lookup acceptance is finite, guarded after COMMIT and checked against current profile/bindings/account/retained recovery deadline. A synchronous failure before runner ownership closes unknown, without refund or resend. Its one fixture unit is a nonrefundable **admitted original-check/owner-work** unit consumed at query admission, not measured receiver cost or a bill. The receiver materializes compact original-identity request and request-bound response frames; adding the canonical fact copy gives three frames of at most 4 KiB each within the 16 KiB reserve. Missing qualified result/framing keeps 16 KiB unknown. Original effect `ProviderFact.byte_count` is separate.
- Malformed signed facts do nothing. Otherwise valid changed receiver/receipt-ID bodies remain immutable protocol-conflict evidence and cannot qualify fresh usage/stop release. An outcome/protocol-only conflict quarantines new binding calls without inventing a contradiction in unchanged usage/stop. Real usage/stop qualification loss inserts its exact original incident before restoring liability; no incident credit, refill or automatic requalification exists.
- Combined parent slots and four-unit planning attribution include old N3 held slots. Recovery remaining is only the selected parent's unspent/unheld protected remainder; shared constraints are generic. Public audit ordinals are parent-local, effect revision is its audit count plus one, and accounting revision combines only its own charge revisions and N3 parent revision. Internal global audit sequence remains private.

The level-4 arithmetic qualification uses `B = ledger_bytes = 67,108,864` and `Q = MAX_INTEGER // (64 * B) = 2,147,483,647`. The connector sets/reads back `max_page_count = B / page_size` before mutations and rejects an already larger retained logical database. SQLite documents the page-count limit/readback and a cell-pointer entry for each stored b-tree cell. The application infers the loose bound of at most `B` live SQL rows; fewer than 64 nonnegative accounting coordinates/intermediates per row, each known at most `Q` with restored residual below `Q`, keep the promoted expressions within signed 64-bit range. This application inference is tied to the inspected expressions, not a general SQLite or production-spend guarantee. [SQLite page cap](https://www.sqlite.org/pragma.html#pragma_max_page_count), [SQLite b-tree format](https://www.sqlite.org/fileformat.html#b_tree_pages).

Raw out-of-domain amounts never enter `SUM`: they remain immutable `receiver_range_violation` evidence with `amount_out_of_range` incident/quarantine. Prior qualified high-water consumption remains, usage uncertainty is restored, and an independently qualified stop stays unchanged. The verifier re-derives classification from raw range and prior receipt-ID history, then checks promoted coordinates and exact original credits. Moderate qualified overruns retain full truth. Old planning at level 4 also retains an out-of-`Q` wire report with `in_arithmetic=0`, owner-control/cancelled fencing, original unknown liability and shared payer quarantine; no automatic late repair follows that qualification loss. Old levels keep their original behavior.

Native history is an additive read on the existing detail path: optional `action_id`/`approval_id`, at most 100 action metadata entries and 100 reviews of the selected action, direct retrieval of any known older scoped UUID. Approval-only selection derives its action within the intent; mismatch/foreign IDs are 404. Historical replies preserve complete old content/original permission and recorded decision dates, but keep current parent/intent context, set `historical=true` and omit review context. Human decision comes from immutable approved/rejected audit evidence checked against `decided_at`; only the selected consumed review can attribute an attempt. UI historical commands are disabled, and returning to current requires a fresh GET. Six lazy effects bundles have 148 keys; accounting has 20 additions in each locale.

### Implementation-plan progress, not acceptance

| Plan task | Current evidence | Required closeout still open |
| --- | --- | --- |
| 1 — contracts/storage/accounting | Source present; original increment 359 passing focused cases, followed by later narrow review regressions | Final frozen-source broad compatibility/range/verifier evidence and independent review |
| 2 — owner/receiver | Source corrections cover current session/final permit/readiness/lookup/result ordering; corrected core had 95 passes | Later-source full backend/API gate and reviewer probes/hash verdict |
| 3 — worker/listener | 179-case selected compatibility/architecture pass; sanitized Windows child and logical guard probes | Final whole-slice compatibility/native evidence; Linux stronger qualification deferred |
| 4 — native HTTP/contracts | Four paths, bounded history and refreshed public generated DTOs are present; narrow queued-read/history cases passed | Final API/contracts/export gate and historical authorization re-review |
| 5 — UI/native/browser | Scoped UI 32 passes plus scoped TS/ESLint/i18n; two lost-preparer smokes and one corrected native success smoke | Final full native phase, desktop/Pixel 7 browser and full frontend/build/budgets |
| 6 — review/evidence/delivery | R1–R20 source corrections recorded; results drafted IN_PROGRESS; manual diagnostic script exists | Independent final hashes/probes/verdict, remaining gates, authorized later diagnostic and root-owned delivery |

The later corrected-core run with 104 passes/one new planning-range fixture/verifier failure is retained as RED evidence, followed by a passing narrow range case; narrow reruns do not relabel that broader run. The first full native phase remains ten passes/seven failures in 519.28 seconds; its private append-wrapper return/kwargs fix and later one-success smoke do not constitute a final 17-case pass. Final review remains OPEN, including exact final hashes and four private independent probes. Browser/full final backend/API/contracts/frontend gates and the manual Azure diagnostic are not yet claimed passed. The [in-progress results](slice_04_results.md) carries exact scope and pending status. No plan-wide completion is inferred from intermediate checks, and N5–N9 remains unstarted.
