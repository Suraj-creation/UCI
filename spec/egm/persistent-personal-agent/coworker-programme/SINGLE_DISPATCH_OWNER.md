# G3 · Give consequential actions one owner

## Scope and current paths

Qualify the closed Slice 4 `message.send` fake receiver with synthetic native accounts. Slice 4 already has one owner thread and transaction for state changes, one adopted action per intent generation, one consumed approval and one durable attempt per intent. The dispatcher reserves one-use handoff before consumption. The attempt carries the original operation UUID, used as its receiver idempotency key. The receiver binds that UUID to the action, attempt, digest, account and target. The immutable canonical bytes also bind workspace, parent, scope, store epoch and permission.

| Entry | Owner and boundary |
| --- | --- |
| Native effect HTTP | Authenticated scope → owner → EffectsStore request, revision or exact decision. Only the original session witness can reach ready discovery, commit admission and pass both receiver cuts. The public API has no direct send. |
| Signed preparation worker | Private registered listener → owner → existing intent and generation. Claim replacement fences the previous holder. Propose can adopt the exact stored draft once. A worker has no intent creation, review, dispatcher, receiver or outcome-check capability. |
| Linked result notice | Native occurrence prepare command → occurrence store → EffectsStore in the same transaction as the immutable one-link-per-notice row. Registered destination and standing policy must qualify. A matching linked prepare returns the same intent. A different destination cannot replace it. The normal worker, human approval and owner handoff are required. |
| Clock, verified fixture signal and routine work | Occurrence tick and signal can admit bounded U2 work and publish an in-app notice. No effect is created or approved by those paths. A separate native prepare command is required. |
| Reconnect, GET receipts and result navigation | Current scoped read → original receipt or selected intent. An original provider outcome check is an explicit bounded lookup of the original admission and retained evidence. It has no forward grant. |

Three gaps remain. First, request replay is found only after the current parent cut and only when an intent was created. A stored refusal can be evaluated again under a new command wrapper. Second, exact generated notice bytes can go through the manual editor as an unlinked message, bypassing standing notice policy. Third, the occurrence view shows the linked status but offers no direct route to the original action, and its generic retry control offers to repeat an unresolved notice preparation.

## Decision and owning files

- In `effects_store.py`, for a native message request, bind the first stored result to the owner scope and request UUID with the full request fingerprint, independent of the command wrapper. Use the existing receipt table in an internal principal namespace and charge its row to the existing cap. An identical new wrapper returns the same disposition and original intent under its own command UUID. Changed content, versions, permission fields or operation under the same request UUID fail closed. The original command receipt retains its own replay semantics. Previously admitted requests still resolve through the existing immutable intent/version/receipt. A request never recorded can be explicitly submitted through current authority. Legacy refusals that have only a command receipt remain recoverable by that original command UUID.
- In `occurrence_policy.py`, share the exact generated subject and body shape. In `effects_store.py` and `ledger.py`, reserve that generated format for the transactional occurrence path and refuse it from native manual request/revision. Existing linked notices and their canonical bytes retain their identity. Older unlinked copies cannot acquire or exercise fresh forward authority. An already admitted scoped legacy copy blocks a new link for that exact notice. Its existing receipt and original lookup remain available. Different manual messages and other operation types retain their authority and identities.
- In `fake_effect_receiver.py`, make an already recorded message operation a lookup-only case even if the same immutable admission reaches the dispatch boundary again. The forward boundary validates the identity and returns no completion fact. Retained evidence is available through the separate guarded lookup. The owner retains its existing one-use reservation and consumes admission once.
- In `OccurrencesSection.tsx` and `EffectReview.tsx`, use document navigation to the same scoped Work URL and focus the exact saved action after the read. Reopening the URL restores that selection after another local action was inspected. Inspecting an unresolved preparation uses GET. Before explicitly retrying that same preparation command, check its scoped original receipt. If it is still unresolved, the existing current-view binding must match before resubmitting the same envelope. This path cannot approve or invoke an effect. Use the existing effect error presentation in `useEffects.ts`, `EffectRequestForm.tsx` and six effect dictionaries for the manual request refusal. No public fields or routes are added.

Preparation discovery excludes queued, unlinked legacy copies before the
worker's bounded candidate limit. A direct claim still checks the same
restriction. The exact detail uses existing refusal states for queued and
prepared copies. Their canonical bytes and receipts stay under the original
record, including original lookup for an admitted copy.

The command ID addresses one transport receipt. For manual messages, the
request UUID within the account, workspace and parent identifies the logical
request, while each occurrence notice has one canonical link. The intent
persists across explicit pre-admission revisions. First admission consumes
one current exact approval and creates one attempt and operation ID in the
same durable commit. The following reads preserve these distinctions.

| Durable evidence | Original read and recovery |
| --- | --- |
| No command committed | The scoped receipt GET reports unresolved. A new write must qualify on its own before it can create a first receipt. |
| Approved, no admission | The receipt records the decision. After owner replacement, a lost original session witness requires a fresh exact decision for that same intent. |
| Admission and explicit pre-invocation refusal | The saved refusal can establish zero invocations and zero committed effects. |
| Admission with no qualified outcome | Keep the original attempt unknown, even when no invocation is visible or the receiver only recorded an invocation. No automatic forward delivery follows. |
| Signed outcome | The original attempt shows the known effect and separate usage and stop evidence. A recorded failure after invocation can show one invocation and zero effects. |

Receipt GETs require the currently authorized native scope and have no
provider effect. A provider lookup takes the immutable admission identity,
current account and recovery permission, and the earlier recovery or
evaluation expiry. It can only query the retained original receiver
operation. Read navigation cannot request that lookup or extend its window.

## Acceptance and execution order

1. Capture failing native HTTP sentinels for refused request rewrap, recovered request after parent change, an exact notice copied into direct HTTP, and durable receiver redelivery after an invocation-only record. Preserve distinct new request UUIDs and scope isolation. Exercise the existing signed worker proposal, replacement and process-crash tests.
2. Implement at the existing owner and receiver cuts. Check exact command, request, intent, action, approval, attempt and operation relationships. A lost first dispatch result can recover one recorded operation and at most one committed effect. A stop before invocation is zero calls. An invocation without a qualified outcome remains unknown. A recorded failed invocation can have zero effects. No original receipt or lookup creates a second dispatch.
3. Verify native occurrence prepare/replay, scope and policy refusal, scheduler segregation, and exact original recovery with receiver counters. Run effects, effects-process, effects-browser, n6-browser and contracts check serially where the Windows harness owns processes. Verify browser keyboard navigation and no action commands from stable scoped links at 1440, 820 and 360 px and Pixel 7 at 412 px. Identify fixture inputs and pair them with native records. Run focused web/backend suites and architecture, types, lint, locale and diff checks.
4. Update owning service, API and web contracts and tracked programme status using only passing evidence. Request an independent fresh-context review of the full diff before committing. Fix and rerun affected checks. Compare both integration previews and verify the shared drafts before and after any local fast-forward.

Live adapters, mailbox adoption, broader provider parity, physical devices and additional platform qualification remain Pending.

## Verified scope

**✓ Done** for the closed native fake test-message operation. Windows 11
build 26200, 64-bit CPython 3.13.15 and SQLite 3.53.1 passed 141 effects
cases and all 17 Windows kernel-job process cases. The final focused native
selection passed 151 cases, including occurrence HTTP and store coverage.
It overlaps the effects suite and includes reuse of the same request and
command IDs under another account and another workspace. The Chromium audits
used the same scoped native HTTP routes, SQLite owner, private preparation
worker and guarded fake receiver.

The native regressions dropped the request before owner ingress and the
response after commit. The original receipt remained unresolved before
ingress, and exact replay recovered the stored original after a parent
change. Rewrapping a refused request retained the refusal after capacity
returned. Distinct requests retained distinct intent IDs. The linked native
notice kept one intent on exact and rewrapped occurrence preparation.
Submitting its generated text directly earned a refusal receipt and no new
intent. Native and process evidence exercised fenced replacement, current
scope and permission checks and original-only recovery. A receiver restart
after an invocation-only record retained one call and zero effects. A proven
pre-invocation refusal stayed at zero calls and zero effects. A linked
operation with a lost outcome recovered the same attempt and operation ID
with one call and one committed effect.

The [effects browser audit](../../../../web/tests/e2e/responsibility-effects.audit.ts)
passed both Chromium 143.0.7499.4 projects on the private Next development
server. Desktop checked 1440, 820 and 360 px. Pixel 7 emulation checked 412
px. Both checked the exact scoped Inbox link, keyboard activation, readable
outcomes and zero action commands from opening the original. The real
receiver recorded one call and one effect per approved message. The separate
document comparison ran with one call and zero effects. The browser supplied
synthetic accounts and draft text, substituted responses for disabled shell
GETs, and injected the excluded audience and attachment field into real
requests. Local fault flags withheld completion and restarted the owner.
The scope, decision, dispatch and reconciliation responses came from the
native backend.

The [occurrence browser audit](../../../../web/tests/e2e/responsibility-occurrences.audit.ts)
passed both Chromium projects with a production Next build and local font
fallbacks. Desktop used a fixture event signal and Pixel 7 used the fixture
schedule. Both used the synthetic occurrence clock, separate signed preparers
and real native effect commands. The audit prepared an independent test
document through native HTTP to exercise reopening after another selection.
At 1440, 820, 360 and 412 px, keyboard activation of **View saved action**
focused the scoped exact review and issued zero additional action commands.
The original link and attempt survived reconciliation. The receiver recorded
two distinct operations across the two accounts, each with one invocation
and one committed effect. The outsider needed qualified access in their own
scope and received 404. The component test for a lost preparation response
uses a scripted GET receipt and pairs with the native receipt, linked replay
and receiver checks. Both passing Playwright runs reported zero skips,
unexpected results, retries or busy read deferrals.

The independent review found that queued legacy copies could fill discovery,
that a repeated link could retain another selected action, and that legacy
and viewport coverage needed expansion. The changes address those findings.
The native legacy fixtures temporarily disable only the notice classifier
to produce pre-G3 queued, prepared and admitted records. The verified
discovery returns newer eligible work under a one-candidate limit. Native
checks cover manual revision refusal, current review and Inbox denial,
unchanged canonical payloads, and recovery of an admitted legacy copy
without a second notice intent or receiver call. The follow-up review found
no actionable issues.

The 87 focused web cases, generated contracts, backend and frontend
architecture, TypeScript, focused Ruff and ESLint, locale parity and
`git diff --check` passed. The first desktop effects run hit
`operation_unfinished` waiting for a response. The retained command receipt
confirmed the intended native refusal. Earlier browser runs also hit owner
busy reads, an outsider GET with 503 and a focus check before the packaged
page had hydrated. An earlier combined native selection also hit an
unfinished worker claim during fixture setup. Passing evidence comes from
the clean serial reruns. An extra web selection found two failures in
public device sign-in tests outside the G3 paths. Those cases
are excluded from the focused count.

### Linux, 2026-11-23

The host ran Ubuntu 24.04.5 LTS on kernel 6.18.44 x86_64, with CPython
3.13.18, SQLite 3.53.1, Node 22.23.5 and npm 10.9.9. Each runner phase used
its own fresh synthetic home. Chrome for Testing 153.0.8010.12 at
`/opt/pw-browsers/chromium` stood in for Playwright 1.57.0's pinned
Chromium 143 (build 1200). No source or test was changed for Linux.

`effects` passed 154 cases with zero skips. `effects-process` passed all 17
cases using Linux native process groups in place of Windows kernel jobs. The
runner printed NOT RUN for stronger Linux hostile-worker OS isolation and
hardware power-loss/restore.

The effects browser audit passed both projects in each of two runs on the
private Next development server, and in each of two packaged runs. All four
runs reported zero skips, unexpected results, flaky cases or retries.
Desktop checked 1440, 820 and 360 px and Pixel 7 emulation checked 412 px.
The audit's retained observations show, per account, one receiver
operation with one call and one committed effect for the approved message,
and one operation with one call and zero effects for the document action.
The native backend restarted twice in each run, and the original-outcome
lookup issued no second call. The browser supplied synthetic accounts and
draft text, injected the excluded audience and attachment field into real
requests, and substituted responses for disabled shell GETs. File-armed
flags withheld one completion, restarted the owner and, while armed for one
saved review, set the owner clock to its deadline for that review's
opted-in expiry reads.

The packaged `n6-browser` occurrence phase passed both projects in each of
two runs, in 87.74 and 86.26 seconds of Playwright time, with zero skips,
unexpected results, flaky cases or retries. The runner confirmed the level 6
store, two separately run preparers, three owner generations and, across the
two accounts, two distinct receiver operations with one invocation and one
committed effect each. Desktop used the fixture event signal and Pixel 7
used the fixture schedule, both on the synthetic occurrence clock.

**Pending** Approval and qualification of a live adapter, provider-specific
idempotency and recovery retention, E1 mailbox adoption, physical devices,
Firefox/WebKit, qualification on the pinned Chromium 143 build, stronger
Linux hostile-worker OS isolation, stronger process isolation on other hosts
and hardware power-loss qualification.
