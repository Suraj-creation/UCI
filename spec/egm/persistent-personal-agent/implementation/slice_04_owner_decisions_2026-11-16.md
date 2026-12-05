# Slice 4 (N4) owner decision round

Date: 2026-11-16. Branch `work`, recovered HEAD `a4b251ec219007761625c95c3637a6c02c01b559`. **Status: all three recommended choices explicitly selected by the owner in the current session.** This records authority/policy selections, not a claim of implementation, qualification, release or complete-design review. The owner has authorized N4 design, implementation, testing and delivery on this Windows machine, with Linux-only qualification deferred. Part XII/§12 of the supplied N4 mandate requires one concise owner round before consequential authority decisions are locked.

The choices below concern user authority and resource policy. Schema layout, function names, factoring, indexes and test organization remain engineering work. D01–D14 retain their governing boundaries. No live provider is activated and no N5–N9 capability is included.

## S4-D1 — Final handoff and control ordering

**Recommended: approve-and-run through one guarded final handoff.** The owner serializes the final authority check and handoff with the existing deployment-wide `G`. It rechecks current responsibility/scope/control, native access, current execution authority/fence, grant, exact action, approval, expiry and combined N3/N4 resource exposure. One SQLite transaction consumes approval once, reserves usage and records the original provider-attempt identity. The transaction commits. With the same guard still held, a short, synchronous trusted adapter acceptance step hands that exact action to the fake receiver. Then the guard is released; waiting for completion and recording/reconciling the result do not hold a database transaction or wait under the guard.

The acceptance step itself is the fake provider's irreversible boundary, not an unchecked queue that can later originate a new effect. A future real adapter must independently qualify its own final handoff; the fake does not qualify a network provider. Time/expiry and current context are checked again immediately before that acceptance; a post-admission refusal is recorded as not handed off, never called success or silently retried.

User consequence: an accepted pause/cancel/revision/revocation ordered before final handoff blocks the send. If handoff won first, the earlier operation may still finish; cancel does not undo it. A crash after durable admission can leave uncertainty even if the receiver may not have been called. Recovery uses the original identity and qualified evidence, never blind resend.

**Alternative: approval and a separate explicit send step.** Preserve the same guarded handoff, but approval only makes an action eligible; the user must separately request its execution. This adds an opportunity to reconsider and an extra interaction for every action. It does not remove the final-check, unknown-outcome or one-time-consumption requirements.

Prepared proposals become owner-held immutable responsibility records; the preparer's departure cannot grant a replacement worker ownership. Approval does not require keeping a planning worker alive while a person reads. Final execution gets its own current owner-controlled attempt/fence. Stale preparers cannot change or dispatch the adopted exact action.

## S4-D2 — Initial operation and approval matrix

**Recommended: two provider-neutral typed test mutations, explicit approval for every action.** The ordinary authenticated responsibility web/HTTP surface is the only initial approval contract. No chat/voice “yes”, model, worker, linked channel or arbitrary tool JSON can approve. The server does not claim it can distinguish a browser from every other HTTP client holding the same native user credentials; qualification is of this exact presentation/decision protocol, not a spoofable client label.

| Operation | Meaning in N4 | Recommended authority |
| --- | --- | --- |
| `message.send` | Deliver exact subject/body to one declared test recipient/audience in the fake receiver | Active named responsibility permission plus exact-action human approval, every time |
| `document.update` | Replace the full content of one declared test document, with its expected target version | Active named responsibility permission plus exact-action human approval, every time |
| Original-operation status lookup | Read-only reconciliation of one original admitted provider identity | Bounded retained recovery authority; no new mutation approval and no permission to resend |
| Money/security/credential changes, real messages/files/accounts, unknown effects | Unsupported | Refuse before dispatch |
| Other surfaces or arbitrary/model-selected providers | Unsupported for N4 approval/execution | No implicit parity |

Payloads carry semantic target/account/audience/content/precondition fields, not fake scenario switches. Scenario faults are controlled by the evaluation harness. The complete canonical content is displayed before approval; a changed target, content, account, scope, permission or consequence-bearing parameter requires a new current review/approval. A fresh command identity cannot reuse a consumed approval. Identical command replay returns the original disposition.

Named permissions are confined to one parent/scope version, explicit operations and targets/audiences, native account/workspace, expiry no later than the evaluation profile, and the existing parent/payer resource limits. Reissuing a permission or revising the parent never refills consumption. Workers cannot issue permissions. Approval expires after **five minutes**, bounded by permission/profile expiry; an invalidating control requires a fresh current review rather than reviving an old button. Scope-changing revisions invalidate unsent actions. An intentional second equivalent action needs a new canonical intent and new approval; replay of the same intent stays one action.

Reusable standing admission remains N6. In this recommended N4 matrix there is no “allow always” or grant that substitutes for exact-action approval. A named permission is an additional authority condition, not a second approval authority or independently replenishable budget.

**Alternative: allow bounded document updates without per-action approval.** Only `document.update` could run under an explicitly selected named grant with fixed target/version constraints, finite aggregate allowance, expiry and revocation; `message.send` would still always need approval. This adds autonomous standing execution authority and a larger grant-policy/test surface. It is not selected by the mandate alone.

## S4-D3 — Recovery allowance and revocation boundary

N3 protects eight parent fixture units but no payer reserve. A shared payer can therefore be exhausted while a parent still has recovery allowance. N4 must not promise lookup capacity it does not reserve.

**Recommended: protect eight units inside the existing 48-unit payer ceiling in level 4.** Forward planning/effects share at most 40 payer units; up to eight are protected for bounded original-operation reconciliation. The existing parent 40 total / eight protected units, four attempts, 1 MiB bytes and payer one open slot remain finite and shared. This is a partition, not eight new units. Old level 1–3 homes remain byte-compatible; the new policy applies only to fresh opted-in level 4 stores.

Forward effect attempts use the accepted N3 worst-case reservation (including 16 fixture units); the fake receiver reports deterministic actual usage and never invented money. A read-only fake lookup uses one fixture unit and remains attributed to its original action/attempt, not a fresh forward allowance. Preparation/content and recovery bytes must also fit the existing shared byte limit. The full design will specify and prove the finite per-operation byte bounds and all combined conservation checks; no second accounting authority is introduced.

After pause/cancel/revision or withdrawal of forward permission, bounded lookup/passive evidence can still resolve the **original** operation only under explicitly retained recovery authority, current account access, the original identity and the evaluation time/resource boundary. It cannot create another effect, reopen the parent, refund unknown use without evidence or create new capacity. Account-access loss or expiry of retained recovery authority stops new lookups. Exhaustion leaves an inspectable unknown obligation. The existing read-only evaluation/inspection limits are not silently extended.

**Alternative: retain N3's unpartitioned 48-unit payer policy.** Reconciliation may run only when both parent and payer have room. Accept that full shared usage can stop lookup with an unresolved unknown even while the parent reserve remains. This retains more forward capacity and provides less protected recovery capacity.

## Scope and verification common to every selection

- One canonical ledger/owner and one trusted final effect boundary; no direct worker/provider credential path.
- Additive fresh-only schema level 4. N3 planning rows remain planning rows; effect/recovery rows share the same allowance pins and combined admission checks.
- Approval, local admission, provider effect certainty and spend certainty are distinct. Missing/failed lookup is not proof of no effect.
- Fake receiver invocation history must survive owner restart sufficiently to distinguish actual recorded acceptance from an unobserved intent. Its test receiver journal contains provider facts, not responsibility/approval/budget authority. No real network is required by the fake path.
- Windows-native fake/owner/API/browser coverage is required where available. Linux-only qualification stays deferred and is never reported passed.
- A fresh independent design challenge must resolve Critical/Important findings before implementation. A fresh implementation review follows final code.
- The owner's separately authorized Azure diagnostic is limited to one focused synthetic request after implementation, with automatic retries disabled and no credentials logged or committed. It is not a registered N4 live provider, a production effect, or N5 implementation. At the initial check, credential values were absent from the visible message/current Azure-named environment. The owner subsequently explicitly authorized `.env` inspection; the primary checkout `.env` contains the required Azure-named settings. No values are printed or copied to these records.

## Selection receipt

The owner responded to all three questions in one round on 2026-11-16:

| Decision | Exact selected answer | Consequence |
| --- | --- | --- |
| S4-D1 / D06 | “Guarded approve-and-run (Recommended)” | Implement the guarded final handoff described above; no separate Send step. |
| S4-D2 / D13 | “Approve every test action (Recommended)” | Explicit native responsibility-page/API approval for each supported fake mutation, five-minute expiry and named scoped permission; no standing autonomous mutation. |
| S4-D3 / D10 recovery | “Protect 8 within 48 (Recommended)” | Level 4 protects eight payer units within 48; forward limit 40; existing parent reserve remains eight. |

These explicit selections resolve the required N4 owner round. Reversible design/planning and the mandated independent design challenge continue; implementation follows resolution of its Critical/Important findings. Routine engineering details within these selected boundaries do not require another owner round. Linux-only checks remain deferred by the owner's current request. The Azure diagnostic authorization is limited as described above and does not activate a live product provider.


### Credential-location clarification (same session)

The owner answered: “you can refer .env and i have pasted the required credentials”. Authorized configuration was found at `C:/Users/Govin/Desktop/deeptutor/DeepTutor/.env`, outside this work checkout. Only relevant variable names were reported: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_CHAT_DEPLOYMENT` (and an unused generic OpenAI key name). No value was echoed/copied or exported into workers/tests. This specific authorization permits the final single diagnostic's credential read; it does not authorize general secret-store inspection, paid regression loops, live product integration or credential commits.
