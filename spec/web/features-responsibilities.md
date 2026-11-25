# Responsibilities browser feature

Implementation contract, 2026-11-12. [API](../backend/api-responsibilities.md), [service](../backend/services/responsibility.md), [evaluation](../../docs-for-user/responsibility-lifecycle-evaluation.md).

## Coworker and Responsibilities experience, 2026-11-25

```mermaid
flowchart LR
  C["Coworker in Chat"] -->|Draft a responsibility| B["Review the outcome and completion criteria"]
  B -->|Accept and track| O["Overview"]
  O --> A["Activity and original receipts"]
  O --> F["Outputs from the fixed sample study"]
  O --> W["Available evaluation tools"]
  O -->|Return to conversation| C
```

- A responsibility link opens **Overview** with the tracked state, saved outcome, completion criteria, and allowed controls. **Activity** owns history and original receipts. **Outputs** owns the fixed offline study's files. **Work tools** is an explicit view for available evaluation tools, with a one-at-a-time disclosure for each tool. Opening a tool remembers its selection in the URL. Older exact action links still open the right tool. Inbox links to a pinned decision, routine result, or original operation continue to open their existing focus views.
- Scope edits and status actions retain their separate confirmations. If a different version arrives with a status dialog open, **Load latest version** rebinds the dialog to the current record. The user still makes the decision on that version. If it no longer allows the action, the dialog explains the limitation.
- **Return to conversation** checks the source on the same account, workspace and responsibility. Switching among the detail views of that record leaves the check active. Leaving the record or losing access retires it.
- The evaluation view distinguishes the sample planner, the fixed offline study, the test receiver, and clock-driven fixtures from the saved outcome. Accounting reads show the configured allowances and labels for the active level. An installation using routine and memory settings without the evaluation clock reports that setup problem when Responsibilities is opened directly. Those tools still require the evaluation runtime and the matched storage binding.
- The native Inbox keeps **Decisions**, **Results**, and **Needs a check** as its three filters. Eligible private study reviews appear in their own Results section, and a routine result stays separately labeled. When only the private review pilot is present, the review-only Inbox still offers **Ready**. **Offers** is a separate link when Study Suggestions is available.
- Coworker identifies the open Chat and names the draft's page lifetime. A saved Chat task signal appears when the matching Coworker turn receives a successful scheduling tool result with a job ID. The task stays in Chat. It creates no responsibility record or new grant. A locked Chat explains that a model grant is also required to use Coworker.

[Current product walkthrough](../egm/persistent-personal-agent/implementation/coworker_personal_agent_product_state_2026-11-25.md) · [Hands-on baseline and corrections](../egm/persistent-personal-agent/implementation/coworker_personal_agent_claims_audit_2026-11-24.md)

### Local verification

- Chromium desktop and phone projects passed the tracking lifecycle audit during the layout work, including original receipts, a lost acknowledgment, and retained-store restarts. Focused runs captured the shared Chat, selected-reply review, accepted scope, and original receipt. The source-return regression delays the scoped source read while the detail view changes.
- Both packaged Coworker projects passed. They exercised the shared Chat, reply-to-review handoff, draft boundaries, account-specific model access, and native Chat draft recovery.
- The standalone Windows build ran a private study review from brief to saved, verified result with a deterministic model. The cross-device browser project reopened the same revision from phone-width Inbox and Continue, and removed the citation when source access was withdrawn.
- Both packaged offline study projects passed. Chromium downloaded all four files, checked their contents and saved source evidence. Four workers stayed alive across both backend replacements, and the study retained the checkpoint that had already been accepted.
- The reviewed-memory journey passed at both widths in separate packaged runs. The desktop project checked correction, original receipt recovery and source withdrawal. The phone project checked deletion and original receipt recovery. Other desktop runs returned busy responses to a native read or command.
- The phone routine project passed, including restart recovery, a private result notice and test delivery. The desktop project reached a recovered study and downloaded its files in an initial run. Full desktop qualification remains open. Replays hit standby, busy reads or a full request queue before sending the synthetic event.
- Both Windows worksheet projects reached owner takeover, generated and downloaded the exact report, and displayed it again after owner restart. The audit now checks the report control in the focused worksheet view after restart. Busy scope or worksheet reads blocked the later full replay before it reached withdrawal and cancellation.
- The focused web suite passed 756 tests across 24 files. The first run passed 23 files and the occurrence file's worker timed out starting. The isolated rerun passed all 23 tests in that file. The frontend architecture, locale and generated contract checks passed.
- The focused backend suite passed 189 tests, including the compatibility and listener tests reported in the Linux baseline and a worker regression for replacement near the end of an outage. The worker gets a new, bounded registration window after it receives a signed stale-owner refusal.
- A separate qualified-storage run passed 95 backend tests covering routine grants, timing, notices, effect deadlines, result custody and reviewed memory.
- The Windows worksheet's native suite passed 41 tests covering the sandbox, saved run state and scoped HTTP operations.
- All browser evidence here comes from local signed-in fixtures. Live model and speech quality, physical devices, and production rollout need their own evidence.

## Private study review

Eligible Chat presents a scoped message picker and a private brief. The accepted command stays associated with its original ID through interrupted transport. The conversation card and Inbox **Ready** use the same workspace URL with the exact study review ID and result revision. The result view rechecks access before showing the recap, worked example, practice answers, citations, or owner actions. The pilot Ready view can open independently of the historical tracking profile.

The authorized result owns its open citation. Account, workspace, result
revision and source revision bind that display. Withdrawal or an access check
takes the quote and source action off-screen. Once access returns, the learner
can choose a citation again. Background updates that keep the same authorized
revision visible preserve the open citation and revealed answers.

The existing result URL requests custody for the matched account, workspace and exact revision. A live result shows its saved review expiry in local date and time. Confirmed withdrawal, expiry awaiting cleanup and removal from AVEN's active review store replace the result with a generic heading, revision label and a localized status. Current denials and temporary failures use the existing load states. When a read withholds the result, the browser drops the citation, answers, source links and result actions and aborts any in-progress export. A later authorized read starts with the result controls closed. The export area and custody alerts explain how to handle downloaded copies where they were saved.

Continue reuses that same revision route. **Keep my place** beside a result section writes the revision and section ID. The section-specific URL focuses and scrolls to its heading after a successful authorized read. Answer visibility remains local. When the authorized detail reports a newer revision, the current revision stays open with an explicit link to the newer one. Source citations carry the conversation branch so that a reopened message lands on the correct path.

**Start guided review** opens the same revision with `guided=1`. The phone view puts the current question and answer field first and advances one comparison at a time. It identifies the pinned source during practice and shows the saved worked example only after an explicit request. The guided route closes the global Coworker panel and hides its launcher. A saved help action stays visible on another device. Finishing displays when a later private check will open. Continue offers **Resume guided review** or **Start unaided check** when the scoped owner reports that state. A due check views the dedicated guided endpoint and renders just the question and submission control. The learner's comparison with the saved reference appears after submission.

## Study suggestions

Eligible Chat home shows at most one available suggestion and links to **All study suggestions**. Coworker uses the same scoped Inbox link in its compact panel. Inbox → **Offers** opens `/responsibilities?view=inbox&filter=offers&dt_workspace=...` independently of the historical native tracking and private study-review profiles.

The browser loads preferences and projected offers under the confirmed account and workspace. Inline mounts request the compact projection. The full Inbox shows available and snoozed items, the current state of selected source checks, and dated history with **Undo** when the server supplies its version. **Why this suggestion?** identifies the objective or question source, due time, checked time and evidence time in the configured time zone. **Review this objective** and **Practice this mistake** use the existing Mastery or Practice route returned after the versioned open action. The client checks that the destination is an internal learning route in the same workspace.

**Offer settings** manages workspace consent, sources, time zone, days, local start and end times, and a daily cap from one to three. Midnight is minute 1440. Shadow and holdout show their own consent copy and settings. Visible suggestions require explicit visible-phase consent. A stale preference edit stays in the form for inspection and can reload the current saved values. Conflicting offer actions refresh the projection. A transport failure during an open permits one retry of the same offer ID and version. An access denial clears titles and actions, and results from a previous account or workspace are discarded. Visible mounts refresh on focus and while the tab is active. Repeated foreground events share an in-flight read. The compact preview has an eight-second read limit. The full Inbox can take up to 20 seconds to check history against current sources. An explicit retry or same-scope mutation can replace an older read. Changing scope or hiding the tab still cancels its personal read.

Chat uses a compact preview with the exact learning action and expandable reason. The adjacent link opens the full Inbox for management. The settings panel closes after a successful save and returns focus to its toggle. Stopping one source requires confirmation and explains where to re-enable it. Offer actions are touch-sized, and labels and status feedback are localized.

An available suggestion can offer **Prepare a review for later** when the private review pilot allows preparation. The Inbox link carries its exact offer ID and version. The private brief reads the matching native source and displays it before the editable title and criteria. The learner can cancel from the dialog footer and return to the original offer where it remains visible. Accepting sends the approved source digest and one original command ID. An interruption keeps that command within the browser's account and workspace scope. The native receipt can reopen the canonical result, and a confirmed receipt miss permits an exact retry.

Native review results show the exact objective or Practice question and link to the authorized learning source. Their citations open a source passage. Chat-based results keep their conversation and branch links. A withdrawn or inaccessible source withholds its quote and learning link.

## Guided review

An eligible saved result with questions links to **Start guided review** on the same account, workspace and exact revision. The `guided=1` route reads the guided endpoint without opening the full result detail. During guided practice the learner sees one saved question, can request the saved worked example, or can reveal the saved reference. The comparison shows the submitted response and available reference and identifies practice with help.

Finishing presents the local date and time of the delayed check when the owner schedules one. The due screen has a generic title, exact revision and one question. The browser withholds source links and labels, earlier answers and references until the learner explicitly submits the check and the owner returns its comparison. Responses stay with the private review. Mastery and Practice continue to own their graded assessments.

Every mutation includes the observed guided version. A conflict or interrupted response triggers an authoritative read. The browser keeps an unsent draft in memory while the same question is current. The shared review reader rechecks access on focus and while visible. Moving to a new question or phase focuses its heading, and the narrow layout keeps the answer field and primary action together.

| Owned source | Responsibility |
| --- | --- |
| `web/app/(workspace)/responsibilities/page.tsx` | Additive workspace route; query `responsibility` selects detail and dt_workspace retains scope. |
| `web/features/responsibilities/ResponsibilitiesPage.tsx` | Shared FeaturePage/PageHeader list/detail/history and tracking controls, read/transport/unknown notices. |
| `ResponsibilityForm.tsx`, `ResponsibilityControls.tsx` in that feature | Explicit scope/tracking review and version-bound confirmation; current-scope comparison on conflict; separate resume/reopening decisions. |
| `model.ts` | Strict unknown-wire validators, scope/instance/epoch/sequence correlation, monotonic snapshots/changes and immutable model updates. |
| `api.ts` | Scoped native HTTP transport, validated DTOs and honest original-command dispositions. |
| `pending.ts` | Strict feature-local sessionStorage, cryptographic UUIDs and bounded metadata-only original recovery. |
| `stream.ts` | Detached EventSource feed, monotonic cut/repair, generation cleanup and finite read-only reconnect. |
| `useAvailability.ts` | Current native principal/workspace/learning-policy qualification before lifecycle data/feed/commands. |
| `useLifecycle.ts` | View lifetime, matching detail/version guard, HTTP readCurrent independent of SSE, pending receipts and explicit read repair. |

All abbreviated feature paths share `web/features/responsibilities/`. Sidebar integration remains in `web/components/sidebar/{SidebarNav.tsx, nav-entries.ts}`; separate index contracts own it. No shared AppShell/chat/provider/runtime lift was introduced.

Positive current native auth and lifecycle availability must match UID/workspace before mounting data/feed or enabling commands; learners, unresolved/failed/off/mismatched availability do not fetch lifecycle content. Retry can reverify a failed native status. Scope/principal/generation change clears the old view, aborts reads and closes subscriptions; logout removes prior principal pending metadata. Expanded, folded More and visible rail destinations preserve dt_workspace and learning-policy visibility.

Admission explicitly accepts tracking_only and displays waiting/execution_unavailable. UI uses shared forms/dialogs/status/alerts/skeletons, escaped user text and localized absolute expiry/inspection times. Confirmation captures record/scope/control tuple; stale confirmation refuses. Conflict preserves editable draft and presents the latest accepted title/outcome/all criteria/version. Load latest rebind is explicit and sends nothing. Paused revision stays paused by default; cancelled reopening is an explicit unchecked choice. No execution/completion/autonomy promise or action grant is presented.

The admission dialog displays the tracking-only notice before the scope fields and keeps **Accept and track** in its footer.

Fresh parsed and scope-matching HTTP snapshot establishes readCurrent; selected controls also require current matching detail, allowed command and all three versions. A socket open never grants a write. Plain socket failure preserves a confirmed HTTP cut during backoff; malformed/gapped changes, read repair in progress/failure and access loss invalidate it. Monotonic validation rejects behind snapshots and foreign epoch/scope/cursor. v1 cursor payload is inspected only to correlate scope/epoch/sequence; the intact server cursor is echoed, never synthesized as authority. Automatic repair is at 1/2/4 seconds, reads only, with explicit Retry after exhaustion; no command resubmission.

Before one POST, sessionStorage records only command_id, operation, creation time and request_id or target_id (max 8 entries, no title/outcome/criteria/token). Failure to read/write/list metadata fails closed. Unknown transport or original lookup retains that entry; Inspect checks GET with the original ID. A receipt settles only that operation, never replaces a newer snapshot/detail. Successful authorized absence permits not_applied; access/source/parse/storage/timeout failures stay unknown. Browser models and mocked rendered tests are distinct from real browser/native HTTP qualification. [Tests](tests.md) records both. Desktop and Pixel 7 emulation passed under the named Windows setup; no physical-phone/provider/production claim.


## November 12, 2026 correction to the initial Slice 1 evidence

The browser requires a principal/workspace/generation-matching availability and holds its immutable reviewed context through a command, original lookup, snapshot or detail request. Each carries `X-Responsibility-Context`. A denied read or write invalidates the stale qualified view. Native account notifications are independent of the server check. An unsuccessful original lookup, including an older server’s 404, keeps the saved command/request IDs. Only the matching committed result resolves it. A never-arriving uncertain original can remain pending indefinitely and blocks a replacement admission.

The editor retains an ordered array of 1–20 completion criteria, each with its own numbered multiline field and independent 1–1000 codepoint validation. Add/remove edits stay in the draft. Load latest rebinds the reviewed version while retaining draft values and resetting explicit resume/reopen choices. A title-only save retains the accepted criterion boundaries and embedded newlines.

## Scoped experience update — 2026-11-20

An eligible Coworker can open a blank responsibility draft or explicitly carry a completed reply that is still visible in its bound native conversation. `web/lib/responsibility-draft.ts` stages one document-local offer with a 45-second lifetime. It binds to the live source generation, exact destination, current principal/workspace and reviewed instance/store context. The URL carries an opaque presentation hint. The receiving page waits for its own writable qualification and fresh lifecycle cut, consumes the offer once, and removes the hint in the current document. A source generation change before navigation, reload, an unexpected route, a workspace/account break or expiry clears the offer. A new conversation has its own untitled review label. The form submits only its native review fields and keeps reply text, conversation title and source identity out of command recovery and persistent browser storage. Navigating away from an open review clears its input. A matching receipt from that editor can open Overview and offer a same-scope return while the owner view remains mounted. The return checks the current native conversation and workspace before navigating.

The review names the owner account and workspace and says **Tracking only** before submission. The editor distinguishes submitting, checking, unresolved and confirmed refusal. **Tracking accepted** requires a matching native receipt, and a recovered acceptance links to its canonical parent. Activity can open an original receipt from an immutable history entry using the current scoped GET. Small screens use a separate detail pane with a scoped list return. Returning to the list restores the selected row, scroll and focus after a fresh scoped snapshot. Explicit Overview, Activity and Outputs views avoid mounting the full work-tools stack. Existing parent and computer deep links remain supported. The Outputs view uses the current verified U2 projection, including its denied/withdrawn behavior. Its artifact GET encodes the allowed filename as a single URL path segment.

Checking workspace access, a transient read failure and confirmed access denial have distinct browser states. Failed registration reads offer a retry. The workspace catalog coalesces concurrent reads within the current account and discards a previous account's in-memory list when the identity boundary changes.

The Responsibilities header and scope review display the name from the current account's native workspace registrations. The local tracking evaluation serves that same safe catalog read so it can display the name of its synthetic workspace.

New original-command metadata is scoped to the qualified store epoch as well as the owner and workspace. An unbound legacy original remains available for an exact scoped receipt lookup and blocks replacement while its disposition is unresolved. A transient authentication read keeps the mounted access check unresolved, hides private views and preserves original IDs. Retrying unresolved identity forces a fresh native authentication read before qualifying availability again. A confirmed sign-out or different account clears the previous owner's browser recovery metadata. Only a typed, command-correlated pre-dispatch busy refusal can establish that a busy POST did not apply. An unavailable original lookup leaves the disposition unresolved.

The sibling Inbox reads only under its own qualified workspace. **Decisions** links to the precise intent, action, approval and review revision. The destination repeats the current native checks and withholds controls if the reviewed action is no longer exact and pending. **Results** links to the precise occurrence and notice. Existing acknowledgement is explicit and uses the original native notice command. **Needs reconciliation** shows original N4 attempts with unresolved or conflicting effect, usage or stop evidence from the scoped Inbox API. A link pins the original intent, action, approval and attempt. The destination rereads that exact subject and exposes only the existing original-outcome check where authorized. Refresh and navigation read only. The same view can recover this browser’s separately saved lifecycle command receipts without resubmitting them. The Inbox issues no operation merely by opening, hides stale report states on scoped invalidation and exposes no background counts outside its route.


## Slice 2 implementation delta — 2026-11-15

The preceding text and corrections remain unchanged. This dated addition describes the planning-handoff section; the independent implementation review and results record are still being completed. [API](../backend/api-responsibilities.md), [service](../backend/services/responsibility.md).

| Owned source (under `web/features/responsibilities/`) | Responsibility |
| --- | --- |
| `handoffModel.ts` | Exact-key validators for the planning-handoff view: literal `synthetic_exercise: true`, `plan_adopted: false`, `adopted: false`, `effect_certainty: 'not_dispatched'`, closed status/basis/ownership sets, attempt status/close-basis pairs, the four-track plan and its U2 fixture values. `acceptView(previous, next, known)` returns the view to show, or null when it is older than the parent cut the page already holds from the feed (lower `last_seq` or `record_version`) or, at the same cut, has a lower `handoff_version`; a view for another responsibility is a protocol failure; a newer parent cut is accepted and flagged `parentAhead`. |
| `useHandoff.ts` | `useHandoff(gate, selected, known)`: polls only while the selected detail is open, never faster than `max(2000 ms, view.min_read_interval_ms)` (the floor is enforced here; the server does not rate-limit the read). A parent change from the feed schedules the next read at the earliest moment the floor allows. An abort signal and the principal/workspace gate discard late replies and stop polling on selection change, principal change or unmount. `handoff_unsupported`, a denial or a protocol-invalid reply hides the section and stops polling; a network or server failure keeps the last view marked stale with its observation time. |
| `handoffStrings.ts` | `useHandoffStrings()` and `ensureHandoffStrings(i18n, language)`: dynamically import `locales/<lang>/handoff.json` for the current language and for English (per-key fallback) and add them to the `app` namespace, idempotently. The hook is true only when both are in the store, reloads on a language change, and a failed import leaves it false. |
| `PlanningHandoffSection.tsx` | Read-only section titled as a synthetic planning exercise: states that the plan is not adopted or executed and that the responsibility's state above is unchanged; per assignment its status, ownership (`active`, `expired`, `absent`, `unknown`), fence, holder, last contact, last checkpoint, attempts with status, close basis, effect certainty and usage, and any proposal as "recorded, not adopted" with the four tracks and their fixture limits labelled author-proposed; observation time; stale and parent-ahead notices. It renders nothing until `useHandoffStrings()` is true, so no raw key or English copy appears while a bundle loads. It renders no control and never derives parent state from the view. |
| `handoffApi.ts` | `readPlanningHandoff(owner, id, signal)` (built on the now-exported `get` of `api.ts`; a separate module so that `api.ts`, which the sidebar reaches through `useAvailability`, does not import the handoff validators and add them to every workspace route): scoped URL, credentials, no-store, reviewed-context header. 404 `handoff_unsupported` is `unsupported`; 401, 403 and 404 `not_found` are `denied`; other failures are read failures. |
| `ResponsibilitiesPage.tsx` (extended) | Mounts the section in the selected detail only; parent rendering, controls, history, stream and pending logic are unchanged. |

The section appears only for a version 2 store; with a version 1 store the browser sees `unsupported` and shows nothing, so Slice 1 behaviour is unchanged. Section text uses the flat `responsibilitiesHandoff.*` keys, kept in the lazy `locales/<lang>/handoff.json` bundle rather than `app.json` ([locales](i18n-locales.md)). The ownership chip reports what the owner observed at `observed_at`, not live liveness; `expired` means the lease lapsed and the fence is not yet committed. Tests are in [tests](tests.md). No desktop or Pixel 7 browser evidence is claimed for this section; that audit (plan T8) is outstanding.


## Slice 3 implementation delta — 2026-11-16

The preceding text, corrections and Slice 2 delta remain unchanged. This dated addition describes the accounting section; the independent implementation review and the results record (`slice_03_results.md`) are still being completed. [API](../backend/api-responsibilities.md), [service](../backend/services/responsibility.md), [locales](i18n-locales.md), [tests](tests.md).

| Owned source (under `web/features/responsibilities/`) | Responsibility |
| --- | --- |
| `accountingModel.ts` | Exact-key validators for `ResponsibilityAccountingView`: literal `synthetic_exercise: true` and `uncertain_resolution: 'original_work_report_only'`, exactly three units in the order `attempts`, `checkpoint_bytes`, `fixture_units` (each attempt reports the same three), closed `waiting`, `outcome` and `constraint` sets, an attempt open exactly while `in_progress`, a constraint named exactly when something waits, at most 100 attempts. `acceptView(previous, next, known)` returns the view to show, or null when it is older than the parent cut the page already holds (lower `last_seq` or `record_version`) or, at the same cut, has a lower `accounting_revision`; a view for another responsibility is a protocol failure; a newer parent cut is accepted and flagged `parentAhead`. |
| `useAccounting.ts` | `useAccounting(gate, selected, known)`: reads only while the selected detail is open, never faster than `ACCOUNTING_FLOOR_MS` (2000 ms; enforced here, the server does not rate-limit the read and the view carries no interval of its own). A parent change from the feed schedules the next read at the earliest moment the floor allows. An abort signal and the principal/workspace gate discard late replies. `accounting_unsupported`, a denial or a protocol-invalid reply hides the section and stops polling; a network or server failure keeps the last view marked stale with its observation time. |
| `accountingStrings.ts` | `useAccountingStrings()` and `ensureAccountingStrings(i18n, language)`: dynamically import `locales/<lang>/accounting.json` for the current language and for English (per-key fallback) into the `app` namespace, idempotently, as `handoffStrings.ts` does. The hook is true only when both are in the store. |
| `accountingApi.ts` | `readResponsibilityAccounting(owner, id, signal)`, a separate module so `api.ts`, which the sidebar reaches through `useAvailability`, does not carry the accounting validators in every workspace route. 404 `accounting_unsupported` is `unsupported`; 401, 403 and 404 `not_found` are `denied`; a body for another responsibility is a protocol failure. |
| `AccountingSection.tsx` | Read-only section "Usage and limits (test exercise)" that says test units are a stand-in measure reported by the planning exercise, not tokens or money. Per unit (Tries, Saved progress, Test units) it shows **Used**, **In use now**, **Uncertain**, **Set aside for recovery** (only where non-zero, which is test units) and **Remaining for new work**, and who measured it; per try its outcome (in progress, finished and reported, stopped before reporting everything, reported after it was stopped, reported more than was set aside) with set aside, used, uncertain and given-back amounts; why new work is waiting, one plain sentence per reason with a line saying whether the limit is this responsibility's own allowance, shared capacity or account setup; a note that an unreported part stays counted as possibly used and is corrected once if the same work reports later; observation time; stale and parent-ahead notices. It renders nothing until `useAccountingStrings()` is true, and every wire value is mapped to a string key, so no wire word (and no "worker", "lease", "fence", "payer" or "reservation") reaches the page. It renders no control and never derives parent state from the view. |
| `ResponsibilitiesPage.tsx` (extended) | Mounts the section in the selected detail only, after the planning-handoff section; parent rendering, controls, history, stream and handoff logic are unchanged. |

The section appears only for a level 3 store; a level 1 or 2 store answers `accounting_unsupported`, the browser sees `unsupported` and shows nothing, so Slice 1 and 2 behaviour is unchanged. Section text uses 39 flat `responsibilitiesAccounting.*` keys in the lazy `locales/<lang>/accounting.json` bundle, not `app.json` ([locales](i18n-locales.md)). The browser scenario (plan T7) exists as code and is described in [tests](tests.md); no desktop or Pixel 7 browser pass is claimed here.


## Slice 3 review correction — 2026-11-16

The validator and section accept three constraints: `own_allowance`, `shared`, and `setup`. Missing/ambiguous usage-account setup renders the setup explanation, separately from shared capacity. The 39-key lazy bundle adds `accountingLimitSetup` in all six languages; shared-capacity wording describes current unavailability without promising later progress. Browser assertions use the same three constraint classes. [Results](../egm/persistent-personal-agent/implementation/slice_03_results.md) records what actually ran; no live execution or browser qualification follows from the existence of these assertions.

## Slice 4 selected-parent effects UI — 2026-11-16

Ownership adds lazy `EffectsSection.tsx`, `EffectRequestForm.tsx`, `EffectReview.tsx`, `effectsApi.ts`, `effectsModel.ts`, `effectsValidation.ts`, `effectsPending.ts`, `effectsStrings.ts`, `useEffects.ts`, `combinedAccountingModel.ts` and `CombinedAccountingSection.tsx` in `web/features/responsibilities/`. Only the selected detail in `ResponsibilitiesPage.tsx` imports the lazy section; root/sidebar consumers do not import effect readers or strings. Existing shared controls, alert/focus patterns, current native qualification and inert React text presentation apply. This is a synthetic test exercise; parent tracking and execution_supported remain unchanged.

The section presents account/workspace/parent/current cuts, fixed target/audience, complete subject/body or content/precondition, canonical digest, narrow permission/deadlines and exact review. Request/revision explicitly accepts bounded preparation; the current native review context is echoed only with the exact approve/reject decision. Approve-and-run has no extra send step. Revoked permissions remain inspectable alongside the immutable action's original permission version. Fresh review, independent outcome/usage/stop certainty, original-only lookup, forward revocation and stopping outcome checks have distinct controls/copy.

Readers validate closed wire models independently of generated type-only imports, require matching scope/parent cuts, reject unsafe amounts and suppress stale selected-parent replies. Pending mutation recovery persists only opaque scoped IDs/operation/time metadata, bounded like existing recovery, and clears on principal changes. An unresolved original blocks blind fresh work; original GET recovery never reissues POST or provider work. Raw JWTs/action bodies are not saved in this recovery store. Full exact content is rendered as inert text without executing markup or loading external media.

Accounting remains v1.0 below level 4. The separate v1.1 parser/renderer uses exact decimal strings and bigint arithmetic for attempts, bytes, fixture units and execution slots, with planning/content/preparation/effect/recovery attribution, consumed/reserved/uncertain/protected remaining recovery and quarantine explanations. The old `accountingModel.ts` validator remains unchanged. Six lazy `effects.json` bundles and matching accounting additions have equal keys. [Results](../egm/persistent-personal-agent/implementation/slice_04_results.md) records real rendered/browser checks and budgets separately from this source contract.

All five attribution sources require all four units; the planning source and selected parent's slot total include open old N3 work. The v1.1 remaining label means remaining within the allowance and includes protected recovery; it does not promise capacity for new forward work. Recovery remaining belongs only to the selected parent; shared contention is generic. Failure/final-usage/stop wording is neutral recorded-evidence wording because a qualified local no-handoff result may have zero observed receiver calls. A valid configured catalogue can contain 200 targets; 201 is refused by the runtime parser.

The selected intent has action-version and review-history controls with at most 100 metadata options each. Optional scoped action/review query selectors fetch the complete original action, permission, human decision and timestamps; current parent and intent cuts stay visible. Historical views are explicitly inspection-only and carry no review context. All historical request/revise/approve/reject/renew/revoke/stop/lookup controls are disabled or absent, including a second guard in submit. Returning to current clears selectors and performs a fresh GET before any current context can enable a decision. An older rejected/unconsumed review cannot acquire the current attempt. Aborts and stale-response suppression also apply to history selection.

With a prior action version selected, **Compare with current** opens a read-only comparison. The comparison requests the current detail through the existing owner-scoped endpoint, then checks the account, workspace, store, parent cut, effect revision and current action identity and digest against the selected history. It shows the exact target, audience, payload and applicable document precondition as plain text. Each changed field and each version’s review status is labeled. Scope or selection changes discard the comparison and abort its pending read.

The original Slice 4 model and rendering gate covered 32 cases and recorded 148 matching keys across six effects bundles. The six accounting bundles had 20 additions each. See the [Slice 4 results](../egm/persistent-personal-agent/implementation/slice_04_results.md) for that slice's qualification scope and the [G4 verification](../egm/persistent-personal-agent/coworker-programme/IMPLEMENTATION_PLAN.md#slice-05-verification) for the later scoped results.

Exact action screens request the typed availability when reading detail. A
current review held during quiet hours keeps its matching action and review
readable, including from a saved Inbox link. The screen explains the hold,
disables Approve and Reject, and offers a read-only refresh. It omits the
fresh-review action while the hold applies. Once a refresh returns a current
review context, the existing decision controls become available for the same
review. Historical and mismatched detail keeps its inspection-only treatment.

Direct Work and a matching saved Inbox review request the owner expiry reason
and accept the strict older detail shapes. A current `review_expired` response
keeps the exact action and saved deadline visible, explains that the decision
window ended and removes both decision controls. The pinned review retains
Back to Inbox and focuses the review heading on opening. Direct Work can
offer the existing guarded fresh-review action. Browser time can disable a
control. The expiry notice and the current-side comparison status require a
qualified owner response for the same account, workspace, store and selection.
Reading or reloading the review issues no effect commands.

The request form explains a scoped `unsupported_target` receipt beside the
destination selector. **View allowed destinations** focuses that selector.
Selection is bound to the operation, target and audience. A disappeared choice
requires an explicit selection from the refreshed catalogue. A current review
links a confirmed permission refusal to the permission details and a standing
policy refusal to the saved action. A proven block before invocation offers **View
saved outcome** and keeps the exact recorded outcome, usage, stop and call
counts readable. Other recorded failures and unknown outcomes keep their
existing presentation. This UI never substitutes a destination or sends a
follow-up command in response to a refusal.

### G5 exact outbound text review

For a test message, the exact native action shows the signed-in account,
approved test recipient, audience, subject, full body and the absence of
attachments. Text remains literal and wraps on narrow screens. The native
form keeps the entered draft on a confirmed content or attachment refusal and
offers keyboard focus on the text fields. An explicit correction returns a
new review. A pending saved record withheld by the current rules offers a
revision on the full Work view and a link that selects that saved intent from
Inbox. A held linked notice opens its read-only saved details. An older
restricted revision can still show its selected digest, review history and
original outcome without redisplaying the text. An open comparison refreshes
the current revision and removes text if the scoped read withholds it.

The client accepts the existing detail and the opt-in disposition, verifies
the saved action/review relationship and offers no approval for a withheld
payload. Policy refusal, quiet hours, and already recorded or uncertain
original operations keep distinct presentations. Test-message attachment
requests have no editor control or delivery path.
[G5 design and evidence](../egm/persistent-personal-agent/coworker-programme/OUTBOUND_DATA_REVIEW.md)

### Saved test action from a result notice

**View saved action** opens the linked intent in its scoped Work view. The
matching loaded review receives keyboard focus. The URL continues to identify
the same intent when a provider outcome becomes known. Reopening it restores
the exact selection and focus after another action was inspected. Following
the link and inspecting an original command receipt use scoped reads. **Check original
outcome** remains an explicit action under the retained recovery permission.

After an uncertain notice preparation response, the browser looks up the
original command before an explicit retry. If the receipt remains unresolved,
the original preparation envelope can be retried only with a matching current
binding. Manual entry of the generated notice format directs the learner to
the linked result notice. [G3 design and evidence](../egm/persistent-personal-agent/coworker-programme/SINGLE_DISPATCH_OWNER.md)

### H4 test-message limits and usage

The exact native test-message review shows maximum attempts, execution slots, accounted bytes and test units, the dispatch deadline, and the parent's protected recovery. Confirmed, reserved, and unconfirmed held amounts appear independently. Partial or conflicting reports display the amount counted from reports alongside the attempt's usage state. Pricing is explicitly unavailable. A fresh capacity refusal disables approval and identifies the blocked unit or owner condition. A changed-capacity rejection preserves and explains the original receipt. Work Accounting continues to expose the selected parent's totals and retained attribution.

The browser opts into the cost projection on the existing scoped GET and validates the closed shape, original attempt identity, and review deadline. Older responses remain readable. Resizing, focus and inspection issue no commands. See the [H4 design and evidence](../egm/persistent-personal-agent/coworker-programme/WORK_COST.md).

## Governed memory on a selected responsibility

`MemorySection.tsx` renders the level-7 review queue, history, scoped recall and retained artifact pages. A proposal starts with owner-entered plain text or an owner-selected U2 artifact version and optional occurrence notice. The owner approves or rejects the separate server-rendered review. Corrections preserve the previous expiry until the owner changes it and create a subsequent review. Deleting the memory series and withdrawing version access use the shared confirmation dialog.

`memoryApi.ts` checks closed responses and sends the existing reviewed native context. Command recovery stores only the operation, command ID, and subject ID in tab-local session storage. Memory text, source bytes, review hashes, and recall queries stay out of browser storage. The panel revalidates on foreground and same-scope tab changes and clears expired content. The [N7 design](../egm/persistent-personal-agent/implementation/slice_07_design.md) describes the retained classes and evaluation boundary.

## Native reconnect and artifact access

In Work → Outputs, a current completed U2 result with a `sources.jsonl` manifest offers **Inspect source evidence**. The disclosure uses the original authenticated, no-store attachment GET and exact manifest byte and SHA-256 checks. `u2Evidence.ts` verifies the complete closed N5 JSONL package and the digest of each retained paraphrase before display. `U2SourceEvidence.tsx` displays the run and literal records in the native layout. Recorded references have no navigation, and the view reports that retrieval details were not recorded.

The disclosure and pending read are scoped to the current owner, workspace, parent, run and manifest. Loss of freshness, relevant access hints, backgrounding or departure from Outputs close it. A deliberate reopen makes a fresh scoped artifact request. The current file download and original receipt use their existing controls. [G11 U2 preview](../egm/persistent-personal-agent/coworker-programme/U2_SOURCE_EVIDENCE.md)

The Responsibilities feed keeps the last observed cut visible with writes disabled while a lost HTTP transport or gateway response is being repaired. A current snapshot can restore versioned HTTP controls during ordinary stream backoff. A refresh requested by a saved command or Retry waits quietly for its new cut and only shows a disconnect warning after an actual transport failure. That warning describes live updates and the saved information currently available, independent of the selected record's tracking state. Explicit access loss clears the view. An idle heartbeat resets the reconnect budget and arms silence detection. A scoped `artifact_access_changed` hint immediately hides U2 download actions and delivery claims while preserving the last confirmed assessment. Overlapping hints coalesce into a fresh scoped `delivery=current` GET. Transient failures retry after 1, 2 and 4 seconds in a visible tab, followed by **Check available downloads**. Access denial hides the section. The dedicated Outputs view can show a generic empty message on an initial 404 for a current parent. A mismatched scope or control version requires the parent view to catch up. The current partial or withdrawn access projection preserves completion and verification. [Continuity and verification record](../egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md)

The occurrence history offers a decision report only when its scoped read includes the current report manifest. `occurrenceApi.ts` binds that manifest to the completed run and any associated notice digest and verifies the original attachment’s length and digest. A matching access hint hides report actions and discards pending downloads while retaining visible notice history. Overlapping hints share one repair, and a newer hint invalidates an in-flight answer. The repair uses up to four scoped GETs with a five-second deadline per read and 1, 2 and 4 second backoffs for transient failures. A confirmed failure or exhausted repair offers **Check available downloads**. A fresh successful read restores access only for the reports it returns. A confirmed local memory withdrawal also sends the scoped hint while the server feed covers changes from other contexts.

## Computer supervision on a selected responsibility

When a focused takeover or stop control disappears during a run update, the panel restores focus to its heading if focus fell to the document. It preserves focus when the owner already moved to a different control.

The lazy `ComputerSection.tsx` panel shows the level-8 worksheet run, confirmed stage and controller, stop or cleanup status, recent actions and any downloadable report. Its focus link retains native scope and responsibility controls while suspending the other detailed panels' reads. A saved takeover receipt confirms the request. The canonical run read distinguishes job stop, scratch and profile cleanup when the runtime has a witness. It enables owner input after confirmed owner control. **Retry cleanup and cancel run** requests cancellation of the original run, with input blocked during the retry. A lost response can be checked using the original cancellation receipt. The owner can start a fresh worksheet after confirmed cancellation when the current runtime and scope qualify. The owner can fill the bounded worksheet, generate a report, withdraw access, or cancel.

`computerApi.ts` uses the reviewed native context, validates the runtime and scoped state, and verifies the attachment’s length and digest. Start carries the observed qualification. The panel displays capabilities of the sealed worksheet and indicates when the pinned image is unavailable. Owner-scoped artifact withdrawal remains available under its existing authority checks. Receipt recovery stores only opaque scoped identifiers and operation, with a separate cancellation receipt. A content-free SSE hint invalidates in-flight observations and prevents publication of an old download, then coalesces one fresh read without discarding an unsaved draft during a same-holder check. [N9 design](../egm/persistent-personal-agent/implementation/slice_09_design.md)
