# AVEN Coworker — Implemented Capabilities

**Branch** `work` · **Reviewed** November 22, 2026 · **Revision** `d372af20d`. All capabilities in this guide are **✓ Done** within their stated scope. For pending expansions and approvals, see [implementation status](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/implementation-status.md).

For current navigation, availability, and the private learning pilots, see the [November 25 product walkthrough](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_personal_agent_product_state_2026-11-25.md).

**Coworker** is a web panel for talking to AVEN in the current conversation. **Responsibilities** is where an eligible user saves an outcome for tracking, reviews decisions and results, and uses the work tools available for that record. A separate review connects the two. [Coworker delivery](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/companion_interaction_delivery_2026-11-14.md) · [Responsibilities UI](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/features-responsibilities.md).

## Where the features are available

| Surface | Current behavior |
|---|---|
| **Coworker** | Appears on supported web pages once AVEN confirms the current account or local user, workspace, chat access, and an available model. Recording and playback depend on the configured voice services and the browser. |
| **Responsibilities and Inbox** | An off-by-default evaluation feature for eligible signed-in accounts and workspaces. The evaluation window allows changes. The read-only inspection window allows scoped reads. AVEN distinguishes checking access, temporary failure to verify, confirmed denial, and inspection. |
| **Work tools** | Panels appear for a selected record where supported by its evaluation profile. The sample planner, test actions, offline study, synthetic routines, governed memory, and isolated worksheet each have their own status and controls. The tracked outcome itself starts at **Waiting for execution support**. |

[Chat access checks](../../web/features/companion/access.ts) · [Default setting](../../deeptutor/services/config/runtime_settings.py) · [Tracking access checks](../../web/features/responsibilities/useAvailability.ts) · [Evaluation windows](../../deeptutor/services/responsibility/config.py).

## 1. Talk to Coworker in the current conversation

- **Open the panel.** **Open coworker** opens a floating panel on eligible workspace pages. It identifies the conversation, workspace and signed-in owner where applicable. On Chat, it follows the conversation the page has finished opening. Elsewhere in the workspace, it can use the already selected ordinary chat without attaching the page’s contents. From supported Settings or utility pages, **Open conversation** takes the user to Chat.
- **Type, choose, and send.** Edit **Message draft**, choose an available **Conversation model**, and select **Send**. The message and response use the same AVEN conversation as the main Chat page. **Open conversation** takes the user to that chat to see the full exchange or continue a step that needs the main page.
- **Stop a reply.** **Cancel response** applies to the reply started by that Coworker send. The panel shows when cancellation is requested, acknowledged, or unconfirmed. Responsibility and work-tool controls are on the selected record.
- **Close or come back.** Dismissing the panel holds unsent text in memory while the same conversation and workspace stay active. A submitted response can continue in the chat. A switch of conversation, workspace or account retires the old editor. After a definite pre-send failure, the text returns to the draft. When the send might already have happened, the panel directs the user to the conversation to check the original message.
- **Use the keyboard or a narrow screen.** The launcher and panel are keyboard operable. Closing returns focus to the launcher when it is still available. If a page opens another dialog, that dialog takes precedence. The panel adapts to a narrower web viewport.

[Launcher and focus](../../web/features/companion/CompanionHost.tsx) · [Panel and send controls](../../web/features/companion/CompanionConversation.tsx) · [Web route behavior](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/app.md#companion-hosts-and-workspace-panel--2026-11-13-c5).

### Record a draft and play the reply

1. Select **Record a message** and grant microphone access if the browser asks. The panel shows **Listening**. **Discard recording** abandons the clip. **Finish and transcribe** puts the recognized text into the editable message draft. The user can change it before selecting **Send**.
2. When the reply from that Coworker send has finished and is still the current visible reply, select **Play aloud**. **Stop audio** ends playback. Closing the panel ends its microphone and audio activity.
3. The panel reports microphone denial, unavailable recording or speech playback, transcription failure, and voice configuration changes. A failed transcription leaves the existing typed text available.

[Recording and playback controls](../../web/features/companion/CompanionConversation.tsx) · [Voice request behavior](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/backend/api-voice.md#2026-11-13-companion-c4-guarded-complete-text-synthesis).

## 2. Draft, review, and accept a responsibility

A responsibility is an owner’s saved outcome and the criteria they will use to judge it. The account and workspace determine who can see or change it.

1. **Open the review.** In **Responsibilities**, choose **Accept a responsibility**. In an eligible chat, Coworker also offers **Draft a responsibility**. **Use this reply as a starting point** carries its current completed reply to the same review. The reply appears under the expandable **Selected reply** reference. The owner still enters their own outcome and criteria.
2. **Read the scope.** **Review and accept** names the workspace and owner. A Coworker handoff identifies the conversation or shows **New conversation (no title)**. Enter **Title**, **Outcome**, and one or more numbered **Completion criteria**. Each criterion has its own field. The form accepts up to 20 criteria, 160 characters for the title, 4,000 for the outcome, and 1,000 per criterion. The **Tracking access window** can be expanded.
3. **Accept for tracking.** Select **Accept and track** after checking the **Tracking only** statement. The saved receipt allows AVEN to show **Tracking accepted** and open the saved record. Its history shows acceptance and the wait for execution support. Opening a draft alone leaves it in review.
4. **Return to the source when offered.** After accepting a Coworker draft linked to an existing chat, the current record view can offer **Return to conversation**. It checks that the conversation is still readable in the same workspace. The reply carried into the review is temporary reference material. The saved scope uses the fields the owner accepted.

[Scope form and reference](../../web/features/responsibilities/ResponsibilityForm.tsx) · [Recorded reply-to-review checks](../../web/tests/e2e/companion.audit.ts) · [Saved tracking transitions](../../deeptutor/services/responsibility/lifecycle.py).

## 3. Follow the record, change its scope, or recover a saved request

Open **Responsibilities** in the sidebar and select a record. The list shows the title, update date and status. On a narrow screen, the detail opens in its own view. **All responsibilities** returns to the list and can restore the selected row, scroll and focus after checking the latest list. Manual tasks remain accessible through **Task Board**.

| View | What the owner can see and do |
|---|---|
| **Overview** | Read the latest outcome, criteria, state and version. Use **Revise scope** to save a new version and keep the earlier changes in history. **Pause tracking**, **Resume tracking**, and **Cancel responsibility** require a confirmation. A revision leaves a paused record paused unless the owner explicitly selects resume. Reopening a cancelled record requires a reviewed revision and an explicit reopen choice. |
| **Activity** | Read the history of accepted and changed scope, including the versions and dates. **Open original receipt** on a saved entry shows what happened to that specific command, including after a reload. |
| **Outputs** | See the current offline study’s verification and available files. Start the study from **Work tools**. |
| **Work tools** | Use the panels enabled for this responsibility. The planning and usage panels provide read-only detail. Other panels offer their own reviewed actions. |

If the tracked record changes while a confirmation is open, AVEN refuses the old confirmation. **Load latest version** lets the owner check the newer scope while keeping their draft edits. During a temporary connection problem, AVEN can show the last confirmed record and hold controls until a current view is verified. Losing access hides the private record. A pause, cancellation, or revision also affects eligible work attached to that version. The individual panels show whether the attached work stopped, needs a fresh approval, or still has an original result to check.

If AVEN may have saved a command before its response was lost, **Check saved result** looks up that original request. The browser keeps the request identity for recovery across reloads in the same tab. An unresolved acceptance holds a replacement acceptance. Once the original receipt is confirmed, AVEN can open the right saved record. The same signed-in account and workspace can inspect and control the record on desktop and phone web. In the recorded two-browser test, a pause reached the other browser and an older confirmation was refused.

[Selected record and recovery](../../web/features/responsibilities/ResponsibilitiesPage.tsx) · [Versioned view and receipts](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/web/features-responsibilities.md) · [Desktop and phone web continuity](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/production_gap_audit_2026-11-20.md#native-browser-evidence).

## 4. Open the exact item in Inbox

**Inbox** sits next to the Responsibilities list. Each item opens its precise record and checks the current workspace and permissions again.

| Filter | What it does |
|---|---|
| **Decisions** | **Review action** opens the current review for a pending test action. Check the target or audience and deadline. If the review changed or expired, AVEN withholds the decision controls and offers a return to Inbox. |
| **Results** | **View result** opens the specific test occurrence and notice. Read the report when available and select **Acknowledge notice** to mark it seen. Past acknowledgments are available under **Acknowledged results**. |
| **Needs reconciliation** | **View original operation** opens a test action with an unknown result, conflicting evidence, or unconfirmed use or stop. If currently permitted, **Check original outcome** checks that original operation. The view also exposes unresolved saved tracking receipts from the current browser. |

Opening and refreshing Inbox only fetches information. The owner decides whether to review, acknowledge or check an original operation. [Inbox implementation](../../web/features/responsibilities/Inbox.tsx) · [Review and original-outcome recovery evidence](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_convergence_2026-11-21.md).

## 5. Inspect sample planning and usage limits

- **Synthetic planning exercise.** With the planning profile enabled, acceptance can queue a sample assignment for a registered background worker. For each scope version, the owner can read the assignment state, current worker, last contact, saved checkpoint, tries and stop or block reason. An eligible replacement can continue from a verified checkpoint. The sample proposal includes two research tracks, a synthesis track and a challenge track. The proposal is stored for inspection and has no execution control.
- **Usage and limits (test exercise).** The owner can see tries, saved progress, and test units used, in use, uncertain, set aside for recovery, and remaining. The combined view adds retained evidence size and concurrent work places across the enabled test tools. Its messages distinguish the responsibility’s own allowance, shared capacity and missing account setup. If a stopped worker’s use is unknown, the held amount stays counted until qualifying evidence arrives for that original attempt. Test units are evaluation counters.

[Plan and checkpoint view](../../web/features/responsibilities/PlanningHandoffSection.tsx) · [Handoff results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_02_results.md) · [Usage results](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_03_results.md) · [Combined usage view](../../web/features/responsibilities/CombinedAccountingSection.tsx).

## 6. Review one test action and check its outcome

The test-action panel supports a test message or test document update against a configured receiver and registered targets.

1. **Prepare.** Pick a target and enter the message subject and body, or enter the replacement content and expected document version. AVEN prepares the action for exact review.
2. **Review and decide.** Review the actual action text, target, audience where applicable, versions and deadline. **Approve and run test action** authorizes that action once. **Reject exact action** records the rejection. A scope or payload change, expired permission, or obsolete review can require a new decision. Earlier action versions and human decisions are inspection-only.
3. **Read what happened.** The result separately shows the test effect, reported use and whether stop was confirmed. It can show confirmed success, failure, an unknown outcome or conflicting evidence. A saved approval records consent. Evidence from the test receiver establishes what happened.
4. **Check or stop.** **Check original outcome** is a read against the same original operation. It is available while recovery permission and its limits allow it. **Stop new test actions** ends permission for later actions. **Stop outcome checks** separately ends new lookups. An action already handed to the receiver can still settle, and the original remains visible under the current access rules.

[Exact review UI](../../web/features/responsibilities/EffectReview.tsx) · [Test-action implementation and verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_04_results.md).

## 7. Run the offline learning-resource study

From **Work tools**, **Start U2 study** runs a fixed offline exercise. It compares retained information on Requests, HTTPX and Python’s `urllib.request` with a sample learner profile. The panel shows that profile, current status, deadline and saved attempts. **Learning fit** and **Access and limitations** can run in parallel. **Synthesis** combines their results. **Challenge** checks the conclusions against the retained evidence. After a confirmed restart, AVEN can keep the completed stage and resume an eligible interrupted one.

The result separately displays file validation, the evidence check, human acceptance status, and owner download access. It can report that the retained evidence does not support a recommendation. **Outputs** provides the currently permitted files:

- `decision_report.md` with the decision, limitations, and study plan.
- `comparison.csv` with the structured comparison.
- `sources.jsonl` with the retained source records.
- `verification.md` with the validation and challenge evidence.

AVEN checks file length and its saved checksum before a download is saved. When access changes, it hides affected download controls while checking the current version. The completed study and its verification can remain visible after a file is withdrawn. This is a controlled study with offline inputs and owner-scoped file access. [Study panel](../../web/features/responsibilities/U2Section.tsx) · [Output files and checks](../../deeptutor/u2_fixture/workload.py) · [Study implementation and recovery](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#n5-offline-u2-implementation-handoff--2026-11-19).

## 8. Authorize a test routine and acknowledge its notices

**Synthetic occurrences** lets the owner authorize bounded repeats of the offline study. The review covers a daily time and time zone, grace minutes for a late scheduled run, maximum occurrences, quiet hours, a daily notice limit and real permission expiry. A named grant belongs to this responsibility. A reusable grant can be attached to a matching accepted scope in the same account and workspace. Each grant is capped at up to three occurrences. The owner chooses which simulated schedule, event or context can start a run and confirms the terms.

- **See what ran.** A due time on the test clock or a permitted simulated signal can start a study under the existing responsibility. The history shows the trigger, admitted or suppressed state, and work status. A grant cannot start the same eligible time slot twice. **Pause routine**, **Resume routine**, and **Revoke routine** control future starts. Resume uses the grant’s remaining allowance. Two blocked study runs under the same routine version can put the routine into **Attention required**.
- **Read and acknowledge.** A completed run can make a private in-app result notice available to the owner. Quiet hours can defer it, and the daily notice limit can suppress it. The owner can open the linked decision report if access is current and explicitly acknowledge that notice. The notice and the work have separate statuses.
- **Rehearse delivery.** **Prepare fake notice** queues a test message to a registered test target. Its exact review and original-outcome checks are the same as other test messages. The schedule and notice timestamps use the test clock. The permission and evaluation windows use real time.

[Routine and notice controls](../../web/features/responsibilities/OccurrencesSection.tsx) · [Schedule and quiet-hour rules](../../deeptutor/services/responsibility/occurrence_policy.py) · [Grant and run behavior](../../deeptutor/services/responsibility/occurrence_store.py) · [Occurrence verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md#n6-closed-occurrences-and-delivery--2026-11-19).

## 9. Review, find, correct, and remove saved memory

**Governed memory** belongs to the selected responsibility. The owner can propose an owner statement or write an interpretation of a specific retained offline study artifact, optionally linked to its occurrence notice. The owner sees the exact text, source version and lifetime, then chooses **Approve memory** or **Reject proposal**. A record can have an expiry or be marked **Exclude from recall**.

- **Find approved memory.** **Search approved memory** looks for matching text in active approved records in the current scope. The panel shows source, approval and version history. Expired and excluded entries stay out of the results.
- **Correct an item.** **Correct memory** opens a new review linked to the earlier version and carries over its expiry. Approving the correction replaces the active text and marks the earlier version superseded.
- **Delete text or withdraw a file.** **Delete memory** clears the text of the selected memory and its prior versions from the active ledger while retaining scoped receipts. **Withdraw artifact access** stops future downloads of that exact version and clears memory text derived from it. Operational source bytes and receipts stay in the ledger. The Outputs and occurrence views recheck access so the old download becomes unavailable there too.

[Memory panel](../../web/features/responsibilities/MemorySection.tsx) · [Recall and update behavior](../../deeptutor/services/responsibility/memory_store.py) · [Memory and withdrawal evidence](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_07_results.md).

## 10. Supervise the isolated Reading Room worksheet

**Computer supervision** runs the fixed **Offline Reading Room worksheet** in a qualified, isolated Windows browser environment. The panel displays runtime readiness, supported worksheet steps, current stage and recent activity. A focused view puts the computer controls on their own view of the same record.

1. **Start sandbox run.** The evaluation runs the scripted worksheet on a sealed local page. The panel shows the last confirmed stage, including worksheet open, form saved, and report generated.
2. **Take over.** **Take over** asks AVEN to stop automated input for the active job. **Takeover request saved** confirms the request. The owner input controls unlock at **Owner control confirmed**, once the original browser job’s stop and required cleanup are confirmed.
3. **Fill the worksheet and get its report.** With owner control, enter the short report draft, choose **Morning** or **Afternoon**, select **Save form**, and then **Generate report**. The owner can download the verified report or choose **Withdraw report access**. The report belongs to that run and accepted scope.
4. **Recover or cancel.** If the job stop or scratch/profile cleanup is uncertain, the panel shows **Cleanup required** and holds input. **Retry cleanup and cancel run** targets the original run. A lost takeover or cancellation response can be checked by its original receipt. **Start a new worksheet** is available after confirmed cancellation and a fresh readiness check. Original recovery and report withdrawal use their own access checks, including when new runs are unavailable.

The browser access and files in this panel are those of the sealed worksheet. [Computer controls](../../web/features/responsibilities/ComputerSection.tsx) · [Supported worksheet runtime](../../deeptutor/services/responsibility/computer_runtime.py) · [Takeover and cleanup verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/slice_09_results.md#worksheet-cleanup-follow-up-2026-11-21).

## 11. Reopen a private study review

**✓ Done — adult pilot.** Select messages from one conversation and accept a private brief. AVEN prepares a recap, questions and a worked example with checked source quotes. After a browser closes, the same result can be opened from Chat or Inbox → **Ready**. The owner can mark it complete, accept a partial result, ask for changes or download the exact allowed revision as Markdown. [Review implementation and checks](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/coworker-implementation-plan.md#5-return-to-the-same-result)

## 12. Continue at the same place in another browser

**✓ Done — signed-in browser flow.** Use **Keep my place** on a chat reply or an authorized review section. Open the same message or exact revision from **Continue** after signing in elsewhere. AVEN checks access and leaves unsent drafts on their original browser. **Pending** on a physical phone for this specific Continue flow. [Continue verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/coworker-implementation-plan.md#step-1b--continue)

## 13. Act on Study Suggestions

**✓ Done — adult pilot.** Opt in under **Inbox → Offers → Offer settings**. AVEN can point to a due Mastery objective or an unresolved Practice mistake and open the exact item. See why the suggestion appeared, snooze or dismiss it, correct a wrong suggestion or stop a source. These decisions leave learning scores untouched. **Pending** for packaged Linux verification and measured usefulness with real participants. [Study Suggestions verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/research/research/aven/coworker-implementation-plan.md#step-2a-and-2b--study-suggestions)

## Verification basis

The scope above was checked against current UI controls and backend code, the EGM slice records, and saved desktop and phone-emulated captures. The November 21 convergence record reports 15 passing packaged browser projects covering chat, tracking, continuity, precise test approvals and recovery, the offline study, routines and Inbox, memory, and the worksheet. Those runs used native AVEN screens and a local backend with controlled accounts and inputs. These evaluation runs used phone emulation. The separate private study-review pilot also recorded a physical Android return check. [Programme ledger](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/programme/PROGRAMME_LEDGER.md) · [Packaged verification](https://github.com/Suraj-creation/UCI/blob/e3632e38a70b7bb5b19cd0868452c564b3c4ea5d/spec/egm/persistent-personal-agent/implementation/coworker_convergence_2026-11-21.md#final-packaged-browser-qualification).
