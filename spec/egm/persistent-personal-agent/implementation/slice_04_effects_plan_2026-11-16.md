# Slice 4 trusted test-effect implementation plan

> **For agentic workers:** execute task by task in this existing `work` checkout using the test-driven and verification-before-completion workflows. Keep one implementer per overlapping area; independent design and implementation reviews remain separate. Do not create a fresh implementation branch.

**Goal:** implement the owner-approved exact-action fake-provider vertical slice with one canonical authority, conservative original-operation reconciliation and combined N3 resource limits.

**Architecture:** additive level 4 in the existing owner-thread SQLite ledger; narrow separate preparation; immutable owner adoption; original-session human approval; one guarded dispatch after COMMIT; bounded off-owner completion; authenticated original evidence; partitioned shared accounting. No real provider or N5–N9 activation.

**Tech stack:** current Python/SQLite/FastAPI/stdlib workers and Next/React/i18next/shared UI. No runtime dependency changes. Windows CPython 3.13.15 / SQLite 3.53.1 and Node 24.14.1 are available; Linux-only qualification is deferred.

**Spec:** [effects design, revision 2](slice_04_effects_design_2026-11-16.md), [selected owner decisions](slice_04_owner_decisions_2026-11-16.md), [investigation](slice_04_investigation_2026-11-16.md). The [fresh written re-review](slice_04_design_review_2026-11-16.md) closed all four candidate-1 Important findings; implementation may proceed within these selected boundaries.

## Global constraints

- One owner/G/lifetime/connection/transaction domain; no provider/worker/HTTP database access.
- No provider method during an open SQLite transaction. No provider wait/sleep on the owner thread or while G/receiver mutex is held.
- Native token/session proof stays RAM-only and excluded from logs/serialization. Final handoff uses the live original ActorProof, not token-free planning access. Lost witness needs fresh review before a new dispatch.
- Canonical exact payload ≤16,384 UTF-8 bytes; request ≤32,768 bytes; approval TTL ≤300 s and every current authority deadline.
- Levels 1–3 DDL hashes and default wire behavior unchanged; only fresh level 4 enables N4.
- Parent 4 attempts / 1,048,576 bytes / 40 units (8 protected); payer 48 units (8 protected, 40 forward) / one execution slot. No scope/permission/retry refill.
- Preparation: one deterministic step/proposal, reservation 1 attempt / 16,384 bytes / 1 fixture unit / one fenced preparation slot. Dispatch: 1 / 278,528 / 16 / one provider slot. Lookup: one recovery unit, bounded bytes and original identity; no fresh forward attempt.
- Resource amounts in the new combined view are exact decimal values; no unsafe JSON integer rounding. Outcome, usage and stop certainty remain separate.
- A conflicting release can restore exposure above caps; record an attributed incident first and quarantine all affected payer forward admissions. Do not refuse truth merely to preserve an apparent cap.
- Fake receiver only; no external network from its path, dynamic provider registry, arbitrary targets/files/tools or live credentials. Any Azure diagnostic is separate, at most one synthetic request after implementation, retries disabled.
- Existing parent state/`execution_supported=false` and original public commands/receipts/SSE remain unchanged. Full frontend route budgets stay unchanged.
- Every test/export uses an external temporary runtime home. One heavy workload at a time; full web checks use `VITEST_MAX_WORKERS=2` and a suitable heap on this 8 GB host.

## File/component contract

Paths are relative to the repository. Exact action/approval/charge identities below are server-generated; none is worker-provided authority.

| Component | Ownership and concrete interface |
| --- | --- |
| `effects_models.py` | Frozen strict public/private DTOs; discriminated `MessageSend`/`DocumentUpdate`, `EffectCommandEnvelope`, `EffectsView`, `EffectDetail`, `EffectCommandResult`, private worker envelopes/provider facts/session witness. Private credentials never export. |
| `effects.py` | Pure canonical serialization/digest, typed validation, authority predicates, independent outcome/usage/stop evidence reduction and transition plans. `canonical_action(context, draft) -> (bytes, sha256)`; `reduce_evidence(state, fact) -> transition`; no IO/clock/IDs. |
| `effects_config.py` | Closed qualified operator file, digest/receiver identity/key fingerprint, level 4 cost/partition bindings; no application-written production configuration or generic provider loader. |
| `effects_schema.py` | `_effect_statements()` / `_effect_anchor_statements()`, immutable STRICT DDL, combined conservation views/guards, indices. No connections or commits. |
| `effects_store.py` | Scoped intent/permission/preparation/action/approval/attempt/evidence/audit/receipt SQL using injected ledger `run`/counted insert and existing transaction. Never owns a connection. |
| `effects_accounting.py` | Attributed charge reserve/evidence/settlement/incident transitions; combined planning/effect/recovery reads/decisions/discovery predicate; verifier and exact combined-accounting DTO. No allowance copy/refill. |
| `effects_owner.py` | Compose the existing owner: session witnesses, separate prep LeaseTable, ready scheduling, trusted internal jobs/reserved ingress, startup/control/sweep and nonblocking completion lifecycle. No second canonical thread. |
| `effects_dispatcher.py` | `TrustedDispatcher` and immutable one-use handoff/completion/lookup handles. Bounded readiness/runner reservations, final native/time validator after all barriers, no SQL handle. |
| `fake_effect_receiver.py` | Qualified fixed target catalogue, owned atomic journal, independent invocation/effect counters, idempotency, deterministic acceptance/completion/lookup and signed evidence. No native authority/ledger/network. |
| `workers/effects_wire.py`, `workers/synthetic_effect_preparer/` | Sibling private signing namespace and deterministic process; stdlib + permitted worker imports only; no provider/native user/storage credentials. |
| `api/routers/responsibility_effects.py` | Native capture, bounded unique-key body parsing, scoped reads/commands/original recovery and privacy-safe errors, mounted alongside existing router. Imports existing same-layer capture/error helpers one-way; no import cycle. |
| `api/contracts/effects_protocol.py` | Explicit manually read effect-body schema bundle; exporter merges its models through the established mechanism. No private worker/session/key model. |
| `web/features/responsibilities/EffectsSection.tsx` and helpers | Selected-parent test permission/request, exact action review, decisions, outcome/lookup/audit. Separate reader/parser/hook/lazy strings; root/sidebar does not import these readers. |

## Fixed canonical schema inventory

All new objects are level 4 additions. `K=(account_id, workspace_id, responsibility_id)`; `I=(K,intent_id,generation)`; `P=(I,preparation_no)`. Parent FKs use the existing canonical responsibility/allowance keys; payer comes from pinned membership. Columns not described as mutable are immutable; no deletes. Counters are bounded integers and monotonic; arithmetic is validated before mutation.

| Table | Required rows, keys and checks |
| --- | --- |
| `effects_binding` | Singleton immutable configuration/catalogue/cost/partition digest and receiver identity/key fingerprint; anchor binds the same canonical store/epoch/accounting file. No raw credential export. |
| `effect_payer_partitions` | Payer PK/FK, protected fixture amount 8; immutable restriction inside existing ceiling, not a second total. Forward capacity must cover accepted parent forward capacity. |
| `effect_runtime_meta` | Singleton receiver-initialized monotonic flag/header fingerprint and global effect-audit sequence; joint initialization only, no approval authority. |
| `effect_permissions` | Permission UUID PK plus K/intent/scope, human issuer, exact operation/target/audience, revision/state, forward expiry and bounded retained recovery terms. References parent allowance; only explicit revoke/expiry transitions. |
| `effect_intents` | Intent UUID PK/K, canonical request identity, current generation/status/fence, created human/time. At most one open preparation/current adopted version; no new occurrence from worker content or command ID. |
| `effect_intent_versions` | I PK, immutable native requested draft/envelope/digest/permission binding/current scope. A revised unsent generation retains old provenance; admitted occurrence cannot be edited into another send. |
| `effect_preparations` | P PK, worker/instance/incarnation/fence, current parent versions, open/closed/basis and original charge. Unique open per intent; holder report monotonic. Owner-fenced remainder unknown, only original live late evidence once. |
| `effect_actions` | Action UUID PK, I unique, preparation provenance, exact canonical typed payload/digest/provider/target/version. Immutable adoption, one per generation. |
| `effect_approvals` | Approval UUID PK/action FK, numbered review/revision, intended human/surface/session-context hash, current parent/permission cut, status, created/expiry/decision/consumption facts. One active review; explicit renew/invalidation, no raw token. |
| `effect_attempts` | Action FK unique (one admission), approval unique, original owner incarnation/fence, provider operation/idempotency identity unique, admission and dimension states, original charge, timestamps. Never reinvoke after ambiguous admission/restart. |
| `effect_lookups` | Lookup UUID PK/original action/attempt, numbered query and command identity, original recovery permission/charge, pending/completed/unknown state. One pending query per operation; no resend or new forward identity. |
| `effect_charges` | Charge UUID/K/payer/permission, original source identity/kind/partition, reserved/consumed/settled/unknown/released quantities by unit and held slot. No independent ceiling; exact current liability derives from original charge + events. |
| `effect_charge_events` | Immutable numbered original-charge/evidence transition, one application per witness/closure; distinguish owner/preparer/provider evidence and original attribution. |
| `effect_evidence` | Immutable receiver/local fact, original operation/action/attempt/digest/identity, canonical bounded body/hash/authentication and receipt identity. Identical replay no-op; altered duplicate/conflict preserved, not overwritten. |
| `effect_budget_incidents` | Immutable original-charge/evidence-pair qualification-loss/overrun incident, exact restored exposure/slot credit and affected payer/provider quarantine. Cannot become new spending authority or auto-clear. |
| `effect_audit` | Ordered scoped effect events, actor role/identity and bounded nonsecret diagnostics/digests. No duplicate raw payload or tokens. Source of subordinate revision; not parent lifecycle completion. |
| `effect_command_receipts` | Scoped native/worker principal + command UUID PK, fingerprint/op/disposition/original bounded result. Replay checks first; conflicting same ID refused; work input materializes only for the current prep holder. |

Every post-creation record row is counted in `handoff_usage` using existing row-cost/payload rules; binding/partition/runtime anchors are fixed creation rows. Extend the verifier's counted inventory, not old table DDL. Essential bounded completion/conflict/settlement writes bypass unrelated operational handoff refusals but remain counted; physical limits still apply. New reserve-trigger guards on old aggregates are new level 4 objects, not edits to old triggers.

## Public and private API contract

Public additions under existing `/api/responsibilities/v1`:

- `GET /responsibilities/{id}/effects`: owned summary/capability/catalogue/permission status and current parent/effect cut; bounded history metadata, no provider calls.
- `GET /responsibilities/{id}/effects/{intent_id}`: full selected action/approval/outcome/audit and current server-authenticated review context; no writes.
- `POST /responsibilities/{id}/effect-commands`: closed `EffectCommandEnvelope`, native command UUID and exact versions/context. Operations: request/revise intent with explicit named test-preparation permission; renew review; approve/reject; stop forward permission/outcome checks; request original lookup. Approve auto-enables the canonical ready pass; no separate public provider endpoint.
- `GET /responsibilities/{id}/effect-commands/{command_id}`: authorized immutable original outcome, never a new mutation/provider call.
- Existing accounting read: retain v1.0 below level 4; add explicit versioned combined accounting DTO at level 4 with coverage/attribution/exact decimal quantities.

Unsupported old stores return `effects_unsupported` without existence disclosure; cross-scope IDs return the existing scoped 404. Native actor comes from the verified dependency/private capture; current JWT expiry/session facts come from the private native `current_approval` port under G, never body fields or a token-free fallback. Existing reviewed-context remains deny-only. New effect review context binds current token/session, owner incarnation and exact action/review facts. Effect outcomes use explicit tagged models; approval is never serialized as provider success.

Private preparation uses `/aven-effects/v1/` on the same controlled listener socket, separate signed domain strings and strict discover/claim/renew/propose/release/result bodies. Reuse registered hello/current instance/session/sequence state; original `/aven-handoff/v1/` strings and protocol 1.0/1.1 bodies remain unchanged. No private approve/dispatch/provider operation exists. Guards allow only the listener and required module imports, with OS-required Windows environment and no Azure/provider/native-user secret inheritance.

## Task 1 — Pure contracts, cost/evidence decisions and level 4 schema

**Files:** create models/pure/config/schema/accounting/store modules; modify ledger registry/thin delegation and owner binding/startup; add `test_effects_domain.py`, `test_effects_ledger.py`; extend the existing DDL pin test deliberately from unknown level 4 to unknown level 5 while retaining all old hashes.

**Consumes:** N3 terms/pins, trusted K/payer resolution, existing transaction/counting callbacks. **Produces:** validated effect configuration; pure typed canonical/evidence plans; additive schema and combined checks; owner-thread-only canonical storage methods.

- [x] Write a canonical identity test before implementation: field-order equivalence; changing each operation/account/target/audience/content/version/scope/permission field changes digest; unknown keys/unsafe values/lone-surrogate or oversized UTF-8 fails generically.
- [x] Write failing table-driven authority/usage/stop reduction tests for success, missing, conflicting, duplicate, forged and late evidence. A higher cost never decreases known consumption; contradicted release restores liability and quarantines the payer.
- [x] Pin existing levels 1/2/3, prove strict prefix extension and fresh-only level 4; add all-or-none reserve/receipt/approval fault tests.
- [x] Implement `canonical_action`, strict DTOs and config, DDL/anchors, counted row inventory and pure transition plans.
- [x] Implement one existing-transaction `EffectStore` with scoped commands/receipts and `EffectAccounting` reserve/evidence/combined projections. Modify planning claim and discovery to use combined facts at level 4; never only check effect callers.
- [x] Verify independent literal amounts: with 32 payer-forward units held, a 16-unit planning request exceeds level 4 forward40; a one-unit recovery query can fit protected8 when its parent/byte allowance permits. At total recovery8, another query refuses and leaves original unknown, not zero.
- [x] Exercise a conflict after another parent took a released slot: the immutable incident restores liability even over the apparent ceiling and every new payer forward admission refuses, including planning. Evidence and existing completion remain recordable.
- [x] Run domain/ledger and unchanged lifecycle/accounting/handoff ledger groups on qualified SQLite, then architecture/import checks. Inspect intended diff and commit one coherent backend storage increment after relevant gates.

Concrete regression shape (real fixtures, no implementation-derived expected total):

```python
def test_released_slot_loses_qualification_after_another_parent_started(env):
    first = env.admit_and_approve("message.send", payer="shared")
    env.confirm(first, used=1, stopped=True)
    second = env.admit_and_approve("document.update", payer="shared")
    env.receive_conflicting_stop(first, stopped=False)
    assert env.payer_exposure("shared").open_slots == 2
    assert env.payer_exposure("shared").quarantined
    assert env.try_planning_claim("shared").reason == "payer_evidence_conflict"
    assert env.original_provider_calls(first) == 1
```

The test fixture helper performs real canonical operations; it belongs in test utilities, never production APIs. `env` fixture operations and values are defined with this task, not supplied by a later task.

## Task 2 — Guarded dispatcher, atomic fake receiver and nonblocking owner jobs

**Files:** create dispatcher/receiver/owner helper modules; modify the existing owner/lifetime/startup/control/sweep, private `access.py` port and real native adapter in `app/container.py`; add `test_effects_owner.py` and `test_fake_effect_receiver.py`.

**Consumes:** committed store transition methods, private session witness, selected policy/cost binding. **Produces:** `owner.effect_view/detail/command/result`, current-session approve-and-run, bounded internal result ingress, current receiver eligibility and original-only lookup.

- [x] Write failing receiver tests: invocation versus effect count, target version CAS, idempotent repeat, atomic accepted mutation/evidence, absent/corrupt/foreign/partial journal and fresh/pending/ready crash cuts.
- [x] Implement fixed derived receiver storage, stable joint anchor with canonical epoch, exact identity/fingerprint verification, one atomic durable accepted record and bounded authenticated evidence. No network or arbitrary path.
- [x] Write real G-barrier tests for accepted control first, handoff first, revoked permission/expired JWT/changed native role or username, expiry after COMMIT before actual acceptance, and no open transaction/provider wait under G.
- [x] Reserve session/runner/ingress/readiness capacity before the mutation that depends on it. Implement original ActorProof RAM witnesses with maximum TTL/capacity, native revalidation twice and startup needs-fresh-review invalidation.
- [x] Implement automatic canonical ready pass only after queued invalidations/reserved results, at most one admission per 500 ms pass. No owner-thread completion/lookup wait or blocking receiver-lock acquisition.
- [x] Implement bounded off-owner completion/lookup handles and reserved authenticated result ingress. A waiter cannot access ledger/native credentials or originate a handoff; receiver locks are released before owner ingress.
- [x] Implement independently qualified outcome/usage/stop reduction, essential evidence persistence, original lookup/no-result/unavailable/late/conflict behavior and conservative liabilities.
- [x] Hold completion/lookup barriers while public owner reads/pause/cancel finish within existing queue contracts. Close/retire all owned runner work with confirmed cleanup; unknown does not become cancellation/reversal.
- [x] Run storage/owner/receiver groups serially, plus existing owner/handoff/accounting regressions; record actual Windows baseline issues separately. Commit after relevant checks and diff/secret inspection.

## Task 3 — Separate preparation process and signed private transport

**Files:** create `workers/effects_wire.py` and `workers/synthetic_effect_preparer/{__init__,__main__,client,prepare,run,guard}.py`; extend private listener by an isolated sibling handler; add `test_effects_worker.py` and worker fixture helpers.

**Consumes:** old registration/current worker session; new canonical intent/prep APIs. **Produces:** separately run deterministic proposer with no approval/provider authority, stable intent recovery, correct current holder late reporting and unchanged old traffic.

- [x] Write literal old wire/fingerprint/response compatibility assertions and new cross-namespace signature/sequence/credential tests before transport changes.
- [x] Write a two-holder test where A stays authenticated after fencing and B owns a greater fence. A cannot adopt/edit/approve/dispatch; only the current holder can produce one owner-adopted action.
- [x] Implement the new closed signing namespace with shared crypto primitives/current sequence state, strict body caps and no user/provider credentials accepted on worker routes.
- [x] Implement an effects-owned `guard.py` (no prohibited import of `synthetic_planner.guard`) and the one-step prepare/claim/renew/propose/release/result loop and one final count under the original holder. Lost claim/proposal replies recover original receipts without transferring work to a re-hello'd instance.
- [x] Adopt once and release the prep lease; advance clock beyond its lease while human review remains pending and prove valid owner-held review still works. New equivalent occurrence needs an explicit human request.
- [x] Spawn the worker in an empty cwd with required Windows system variables but no home/store/native/Azure/provider credentials. Test logical guard denial of storage/wrong-socket/direct-provider paths using OS-portable operations; Linux unprivileged containment is deferred explicitly.
- [x] Run new worker plus unchanged handoff wire/listener/planner compatibility groups and architecture/import checks; commit bounded transport/worker increment.

## Task 4 — Native HTTP and generated contracts

**Files:** create `api/routers/responsibility_effects.py`, `api/contracts/effects_protocol.py`; modify app/router/export mounting and accounting response union; add `test_effects_http.py`; regenerate only through established exporter/generator.

**Consumes:** owner methods/private verified session capture. **Produces:** four additive scoped effect paths, original outcomes, exact-action review context, level 4 accounting schema; old public APIs remain compatible.

- [x] Write native-auth HTTP tests: full exact payload read and approve → one admitted fake call; wrong user/workspace/actor/session/context/surface, malformed/duplicate/oversized input, changed digest/version/target and expired/revoked permission never invoke.
- [x] Implement bounded duplicate-key JSON parsing and generic privacy-safe failures. Capture native proof/JWT expiry from verified dependencies; body assertions never become authority.
- [x] Mount new router one-way alongside the existing router; preserve no-store/error and reviewed-context behavior. New private models never export.
- [x] Test two concurrent distinct command consumers of one approval: one admission/invocation, one original/refusal; exact duplicate command returns original without another effect/query.
- [x] Test command response lost after COMMIT, original GET under current authorization, and unavailable original lookup remains unknown rather than absence.
- [x] Extend protocol export bundle and run contracts generation/check with temporary runtime homes; preserve turn-v2 hashes and baseline schema behavior below level 4. Update exact API operation-id assertions intentionally.
- [x] Run relevant API/architecture contracts and inspect generated deltas; commit only intended typed-contract changes.

## Task 5 — Selected-parent UI, localization and Windows-native end-to-end evidence

**Files:** create lazy effect reader/parser/hook/strings/section and focused request/review/outcome subcomponents as needed; modify selected detail mount and versioned accounting UI; six `effects.json` locales; new model/component/browser/process tests and portable fixture assembly; extend the existing public verification script with effect phases.

**Consumes:** generated contracts, same native principal/workspace gate, parent cuts and subordinate revisions. **Produces:** full contextual test permission/preparation/review/approve/reject/outcome/lookup experience, desktop/Pixel 7 and actual Windows process evidence.

- [x] Write parser and rendered tests for all closed status sets, decimal exactness, old v1.0 accounting, current full payload, no hidden consequence/truncation, no duplicate click authority, stale reply/context suppression and resource exhaustion.
- [x] Implement only existing shared controls/alerts/focus/polling/lazy patterns. Exact content is inert text; neither markup nor an external media request executes while reviewing. Use complete native account/target/audience/precondition presentation.
- [x] Add six matching lazy locale bundles. Keep reader/strings out of the global/sidebar API; extend i18n tooling and tests deliberately.
- [x] Add Windows process fixture using confirmed owned process-tree termination, not killing only a virtualenv launcher. Preserve OS-required system environment. Test owner admission/receiver acceptance/persistence/recovery crash cuts, worker replacement, and bounded control responsiveness while completion is delayed.
- [x] Add desktop/Pixel 7 real-backend browser cases: prepare and inspect exact message, approve once, lost response → unknown, restart, original lookup → confirmation with no resend; document version/edit/control/review cases and second-user denial. Keep all acceptance checks individually mapped.
- [x] Extend verification phases `effects`, `effects-process`, `effects-browser`; platform-specific stronger Linux checks report deferred/NOT RUN separately, never a pass. Preserve all earlier phase meanings.
- [x] Run component/i18n/contracts/architecture, the new native process/browser phases serially, then exact full `npm run check` including unchanged budgets. Record any old companion failure without silently calling it fixed. Commit the integrated UI/harness increment after checks.

## Task 6 — Independent final review, focused Azure diagnostic, results and delivery

**Files:** owning contracts/guide/indexes/manifest/acceptance/traceability/fixture catalogue, N4 results/ledger/handoff and inventory; optional manual Azure smoke script only when credentials are actually supplied.

- [x] Complete the individually identified fixture matrix below from actual results. Independent reviewer reads final source/tests and tests bypasses, races, original evidence and resource truth; correct Critical/Important findings with failing regressions and rerun/re-review.
- [x] Run full responsibility/architecture/API, architecture/imports/contracts, all relevant old/new harness phases and exact full frontend on final runtime sources, one heavy workload at a time. Preserve source/commit identity and actual counts/statuses. Deferred Linux stays distinct.
- [x] Only after implementation, if the authorized Azure credentials/endpoint/deployment are available, perform one synthetic diagnostic with SDK retries disabled and bounded output. Validate model-proposed typed draft through the same fake flow; model never approves or receives receiver/user credentials. Save only sanitized input/output/usage/outcome. Missing credentials or a failed single call is reported, not an excuse for paid retries or N5 activation.
- [x] Reconcile source/generated models, localization, owning docs and the actual file inventory. Record design deviations, independent/controller evidence, exact environment, all failure counts and unimplemented/qualification boundaries.
- [x] Verify branch/full diff/staged/unstaged/untracked/secrets/artifacts; commit logical work. Fetch before a normal push only to verified `origin/work`; reconcile unexpected advancement safely. Confirm remote tip and clean tracked tree. Do not start N5.

## Individually reported N4 acceptance catalogue

| ID | Required oracle | Primary task/test |
| --- | --- | --- |
| N4-ID01 | Same semantic typed bytes stable; each security-bearing change differs; unknown/oversize refuses | 1 / domain |
| N4-PREP01 | One current holder/adoption; stale/replaced/expired worker cannot change occurrence | 1,3 / ledger, worker |
| N4-PREP02 | Lost reply/restart reuses intent; human wait outlives prep lease | 2,3 / owner, worker, process |
| N4-APR01 | Full exact action/context; wrong actor/account/audience/surface/session denied | 2,4,5 / owner, HTTP, browser |
| N4-APR02 | One-time consume; two consumers/passes/replayed IDs never another effect | 1,4 / ledger, HTTP |
| N4-APR03 | Expired/revoked/changed payload/scope/control needs current approval | 2,4 / owner, HTTP |
| N4-SEND01 | One guarded handoff, no open SQL transaction or wait under G/owner | 2 / owner, receiver |
| N4-SEND02 | Accepted control first → zero calls/effects; handoff first → honest late fact | 2,5 / owner, process |
| N4-FAKE01 | Invocation versus effect and provider idempotency recorded independently | 2 / receiver |
| N4-FAKE02 | Success/rejection; pre/post-accept timeout; lost/delayed/duplicate/conflicting result | 2,5 / receiver, owner, process |
| N4-REC01 | Lookup success/failure/unknown/no-result/unavailable; no blind resend | 2,5 / owner, process, browser |
| N4-REC02 | Correct original late identity; forged/tampered/mismatched callback denied | 1,2,4 / ledger, owner, HTTP |
| N4-CRASH01 | Each admission/acceptance/persistence/lookup/restart cut remains truthful | 2,5 / receiver, process |
| N4-BUD01 | Combined planning/effect/recovery all-or-none, same parent/payer pins | 1 / ledger |
| N4-BUD02 | Protected recovery partition and exhaustion; no new retry/permission allowance | 1,2 / ledger, owner |
| N4-BUD03 | Late lost qualification restores exposure even over caps and quarantines payer | 1,2 / ledger, owner |
| N4-SEC01 | Direct worker/provider/approval bypass, credentials and unsupported kinds denied | 3,4 / worker, HTTP |
| N4-UI01 | Exact review/status/lookup and responsive accessible contextual flow | 5 / component, browser |
| N4-COMP01 | Levels 1–3 hashes/old traffic, native public commands/SSE and route budgets preserved | all / existing compatibility + full gates |

The results record reports each as Pass/Fail/Blocked/Not run with exact evidence; grouping into deep tests does not merge their outcomes. Existing FX-DUP-03/04, FX-STL-01, FX-CPR/CPO, FX-RCP/UNK/KIL and B-LR02 assertions map here only where actually exercised. Hardware/power-loss/restore and hostile-worker OS isolation are not inferred from fake/native process tests.

## Controller execution record — 2026-11-17

Implementation and required check invocations are complete on the reviewed source, with actual failures/blockers retained in [results](slice_04_results.md). Checkmarks record work performed, not an assertion that every global command passed. N4 fake/native tests113/113 and17/17, browser2/2 and individual contracts/build/budget stages pass. Exact full frontend and older qualification blockers remain explicit under the mandate's honest-blocker definition of done. One authorized Azure request returned HTTP400 without retries. Records validation and normal delivery through `be42e5d8c21e68281a2f426df8d6c82f30336833` are verified; the documentation-only receipt follows without executable changes. No N5–N9 work was started.
