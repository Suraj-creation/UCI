# Coworker Product and UX Specification — next work

**Status** Planning draft for the visual design pass, revised after the November 21 review (enforced run boundary, status semantics, withdrawal rules, learning evidence, first design pass scope) · **Date** 2026-11-21 · **Inspected checkout** `work` @ `f37c3fd4a74184788caaf6083b1c0565d0221908`.

This document describes the next Coworker experiences in plain language. For each one it gives the entry point, the exact information shown, the user’s choices, the state transitions, error and recovery behavior, permissions, accessibility and acceptance checks. Every claim about current behavior links to the code or test that supports it. Gaps and provider evidence are in the [gap analysis](agent-capability-gap-analysis.md). Build order and architecture are in the [roadmap](recommended-capability-roadmap.md). Current behavior is in the [implemented capabilities](../aven-coworker-implemented-capabilities.md).

**Labels.** **Today** means behavior that exists in the inspected checkout, with its classification (Product, Closed evaluation, Harness only, UI > backend). **Proposed** means behavior this spec asks for. **Decision** points to an open question in [§12](#12-decisions-that-need-more-evidence).

## Implementation status by experience

Checked against `work` through `d372af20d`. The detailed journeys below include both the implemented slices and the intended experience. Status applies to each row’s stated scope. Decisions awaiting evidence or approval stay **Pending** in [§12](#12-decisions-that-need-more-evidence).

| Experience | Status | Feature or acceptance scope |
|---|---|---|
| Shared behavior | ✓ Done | Native owner controls and original receipts within the closed evaluation. Private review also records run status separately from owner closure. |
| Shared behavior | Pending | Common work and decision state across new work kinds, linked channels, canonical search and all renderers. |
| A · Continue | ✓ Done | Up to three items, exact chat and review places, saved section focus, sign-in return, and idle turn replay. Windows and Linux packaged browser checks. |
| A · Continue | Pending | Physical phone proof, additional work kinds and linked clients. |
| B · Study review | ✓ Done | Adult enrollment, single-conversation picker and confirmed brief, protected execution, criterion checks, and partial or complete owner decisions. |
| B · Study review | ✓ Done | Same private revision through Chat and Inbox, access-checked Markdown, and recovery evidence within the named pilot. |
| B · Study review | Pending | Full cohort latency and usage and remaining integrated exit cases below. |
| C · Study Suggestions | ✓ Done | Separate shadow and visible consent, holdout assignment, quiet hours, daily cap, stable signals and history, within the adult pilot. |
| C · Study Suggestions | ✓ Done | Exact Mastery and Practice destinations, scoped reason and timing, snooze, dismiss, stop, reversible corrections and source rechecks. Native and packaged Windows browser evidence. |
| C · Study Suggestions | Pending | Packaged Linux, real relevance and timing labels, visible usefulness and later unaided recall measurement. |
| C · Adaptive help | Pending | Guided recap, three-question session, teach-back, preparation for later, daily brief, time-boxed plan, added sources and guardian permission. |
| D · Contextual research | Pending | Accepted research brief, additional authorized sources, checkpointed claims and evidence, work questions and partial result. |
| E · Result formats | ✓ Done | Access-checked Markdown for one private study-review revision. |
| E · Result formats | Pending | Shared canonical result, equivalent PDF and DOCX, separately reviewed slide editions, previews and withdrawal across those read paths. |
| F · CLI delegation | ✓ Done | Shared-server refusal and bounded local process stop in allowed settings. |
| F · CLI delegation | Pending | Per-user host and credentials, job-specific scope, exact resume, artifact handoff and operational proof. |
| Cohorts and delivery | Pending | Learner, guardian, educator and institution policies and permission tests, independent decision notices and external delivery. |
| Quality and launch | Pending | Broader accessibility, physical devices and live reliability evidence beyond the checks already recorded for each pilot. |

## Contents

1. [Who this is for and what “dependable” means](#1-who-this-is-for-and-what-dependable-means)
2. [Shared objects, states and wording](#2-shared-objects-states-and-wording)
3. [Experience A — Continue on another device](#3-experience-a--continue-on-another-device)
4. [Experience B — Prepare a study review from one session (first milestone)](#4-experience-b--prepare-a-study-review-from-one-session-first-milestone)
5. [Experience C — Proactive, adaptive learning help](#5-experience-c--proactive-adaptive-learning-help)
6. [Experience D — Research a concern from an earlier conversation](#6-experience-d--research-a-concern-from-an-earlier-conversation)
7. [Experience E — One result, many formats](#7-experience-e--one-result-many-formats)
8. [Experience F — Delegate to a CLI the person already uses](#8-experience-f--delegate-to-a-cli-the-person-already-uses)
9. [Permissions by cohort](#9-permissions-by-cohort)
10. [Accessibility, language and small screens](#10-accessibility-language-and-small-screens)
11. [Measurement](#11-measurement)
12. [Decisions that need more evidence](#12-decisions-that-need-more-evidence)
13. [First implementation slice](#13-first-implementation-slice)
14. [Hand-off to visual design](#14-hand-off-to-visual-design)

## 1. Who this is for and what “dependable” means

| Cohort | Typical need | Default reach |
|---|---|---|
| **Younger learners (6–12)** | Short reviews, encouragement, nothing that leaves the app | In-app offers only, enabled per kind by a guardian or admin |
| **Teen learners (13–15)** | Exam prep, catching up after a missed lesson | In-app offers; self-service snooze and stop; guardian enablement per kind |
| **Adult learners** | Spaced review, study planning, research for coursework | Standard account; opt in per offer kind |
| **Educators** | Follow up on a lesson objective, see shared progress, publish study templates | An enforced educator role scoped to class workspaces (does not exist today) |
| **Institution administrators** | Turn kinds on or off per cohort, retention, offboarding | Admin policy; no content access by default |
| **Working professionals** | Research a concern, prepare for a meeting, track an open decision, draft a progress brief, delegate to a CLI | Standard account; execution hosts only where entitled |

**Dependable** means five things the user can check at any time. These are the acceptance spine for every experience below.

1. **Where it came from.** Every offer, work item and result names its exact source and when that source was last checked.
2. **What it is allowed to do.** The accepted scope, sources, destination and limits are visible, and they change only through a reviewed revision.
3. **What actually happened.** Saved, running, needs input, partial, ready, failed and unknown are distinct, and unknown is never shown as success or failure.
4. **How to get back.** From Chat, Inbox, a notification or Outputs, one action reopens the same item in the same account and workspace on any supported browser.
5. **How to stop it.** Snooze, dismiss, stop this kind, pause, cancel and revoke each have a stated effect, and the effect is confirmed.

## 2. Shared objects, states and wording

### 2.1 Objects

| Object | What it is | Today | Proposed |
|---|---|---|---|
| **Conversation** | An AVEN chat session and its turns | Product. [`service.py`](../../../deeptutor/app/service.py) | Add a message anchor for resume targets |
| **Work item** | User-facing name for a responsibility: an accepted outcome with criteria, sources, limits and destination | Closed evaluation, tracking only. [`lifecycle.py`](../../../deeptutor/services/responsibility/lifecycle.py) | Add execution policy, origin and source ([gap §1.3](agent-capability-gap-analysis.md#13-what-has-to-change-for-a-learners-own-outcome-to-run-and-complete)) |
| **Run** | One execution attempt series for a work item revision, with checkpoints | U2 runs only. [`u2_store.py`](../../../deeptutor/services/responsibility/u2_store.py) | General run under the owner |
| **Offer** | A private suggestion with a reason, source and choices | None | New durable record (GAP-46) |
| **Decision** | An exact approval of an action | Closed evaluation, fake effects. [`EffectReview.tsx`](../../../web/features/responsibilities/EffectReview.tsx) | Reused unchanged |
| **Question** | A request for input during a run | None | New Inbox item (GAP-36) |
| **Result** | A canonical, revisioned document with sections, claims, tables, citations and media references | None (markdown strings) | New (GAP-47) |
| **Edition** | A reviewed variant of a result for a format that condenses or rewrites (deck, handout, infographic) | None | New |
| **Export** | A rendered file of one result revision or edition in one format | Model-written files; DOCX from client markdown | New render job |
| **Resume target** | A server-held pointer to the exact place to return to | None (client memory) | New (GAP-27) |
| **Execution host** | A named machine or cloud environment where an external runtime runs, with an online state and an account fingerprint | None (AVEN server host only) | New (GAP-31) |

### 2.2 Work item and run states

| State shown | Internal | Meaning | User actions |
|---|---|---|---|
| **Saved — tracking only** | `waiting` / `execution_unavailable` | Today’s only outcome of acceptance | Revise, pause, cancel |
| **Queued** | `waiting` / `queued` (new) | Accepted for execution, waiting for capacity | Pause, cancel, open source |
| **Working** | `running` | A run holds a lease; the last checkpoint is shown | Add a note, pause, cancel |
| **Needs your input** | `running` + open question | Waiting on a question | Answer, cancel |
| **Waiting for a decision** | `running` + open decision | Waiting on an exact approval | Review |
| **Blocked** | `waiting` / named blocker | Source unreadable, access lost, budget, host offline | The named fix, cancel |
| **Paused** | `paused` | No new run steps start | Resume, cancel |
| **Ready to review** | run outcome `ready`; parent still `running`, awaiting owner closure | The result passed every automatic check | **Mark complete**, **Ask for changes** |
| **Partial result available** | run outcome `partial`; parent still `running`, awaiting owner closure | The run ended with some criteria unmet; the gaps are listed | **Accept as partial**, **Ask for changes**, **Cancel** |
| **Completed** | `completed` | The owner marked a ready result complete | Reopen, export, revise |
| **Accepted as partial** | `partially_completed` | The owner accepted a partial result; the unmet criteria stay listed | Reopen, export, revise |
| **Couldn’t finish** | `failed` | Attempts exhausted; the reason is shown | Retry (new run), revise, cancel |
| **Stopping…** | cancel or pause accepted; run fenced; in-flight step not yet confirmed ended | No new step will start. One step may still be finishing. | Wait; **Check status** |
| **Stop not confirmed** | fence recorded; the in-flight step’s end is unconfirmed after its deadline | No new step will start, but AVEN cannot prove the last step ended | **Check status**; usage held until settled |
| **Cancelled** | `cancelled`, stop confirmed | Stopped by the owner, and every in-flight step is confirmed ended; steps that finished before the stop are listed | Reopen through revision |
| **Outcome unknown** | receipt `unknown` | A command may have applied; the original is being checked | **Check saved result** |

Transitions into **Working**, **Ready to review**, **Partial result available** and **Couldn’t finish** are server-only and describe the run. Only owner commands cause **Completed**, **Accepted as partial**, **Paused**, **Cancelled** and revisions. A cancel or pause produces two separate events: **fenced** (no new step can start; recorded at once) and **stop confirmed** (every in-flight step has ended, or its deadline passed with proof it did not run). The UI shows **Stopping…** between them and **Stop not confirmed** if the deadline passes without proof. Usage reserved for an in-flight step stays **held** until the stop is confirmed or late evidence settles it ([`accounting.py`](../../../deeptutor/services/responsibility/accounting.py) already holds unknown use).

### 2.2a What each status proves

| Status or word | Proves | Does not prove |
|---|---|---|
| **Saved** | AVEN holds a receipt for this exact command id | That work has started |
| **Outcome unknown** | A command id was sent; no receipt has been read back | That it was or was not applied |
| **Not received** | AVEN has no reservation or receipt for this id after the originating device retried | Anything on another device; only the originating device can resend it |
| **Queued / Working** | A run exists for this revision; Working means a live lease | That a step will succeed |
| **Ready to review** | Every automatic check passed on a result whose sources were accessible at publication | That the owner agrees, or that the content is correct beyond the checks |
| **Partial result available** | The run ended; named criteria failed or could not be checked | Owner acceptance |
| **Completed / Accepted as partial** | The owner made that decision on that result revision | Anything about later revisions |
| **Stopping…** | No new step can start | That the in-flight step ended |
| **Cancelled** | Fenced and every in-flight step confirmed ended | That earlier finished steps were undone |
| **Stop not confirmed** | Fenced; the end of the last step is unproven | Either outcome; usage stays held |

### 2.3 Offer states

`proposed → shown → (accepted | snoozed | dismissed | expired | suppressed)`. A snoozed offer returns as `shown` at its new time, if it is still eligible. **Stop offers like this** sets the kind’s opt-in to off and dismisses every open offer of that kind. `suppressed` records why an eligible signal produced no visible offer: quiet hours, daily cap, duplicate, stale source, opt-in off, or access lost. Only accepting creates work.

### 2.4 Wording rules

- Name the source with its human label and its date: “From your Mastery review of *Photosynthesis — light reactions*, due today.”
- Say **Saved** only when a receipt confirms it. Say **We couldn’t confirm this was saved** when the receipt is unknown.
- Never say “done” for a run that finished without the owner’s closure. Say **Ready to review**.
- Say what a control does: **Snooze until tomorrow 4 pm**, **Stop review offers for this course**.

### 2.5 Source change, withdrawal and revocation on every surface

Three different events, three rules. They apply to every surface that can show a result or its excerpts.

| Event | Meaning | Rule |
|---|---|---|
| **Source updated** | A newer revision of the source exists; the user still has access to the pinned revision | The result stays fully visible with **Based on an older version** and **Prepare a new review**. |
| **Source withdrawn** | The source owner or administrator removed the source or the pinned revision | Hide protected excerpts and derived content (recap, questions, claims, exports). Keep title, status and the fact of withdrawal. A later policy may restore display. |
| **Permission revoked** | The user lost access to the source, the workspace or the item | Hide protected excerpts and derived content. If the item itself is no longer accessible, hide the title too and show **You no longer have access to this item**. |
| **Policy pending** | Access is being rechecked or a policy decision is outstanding | Treat as revoked until resolved: show **Checking access…** with no excerpt. |

| Surface | Updated | Withdrawn | Revoked or pending |
|---|---|---|---|
| Result view | Full, with older-version label | Title, status, withdrawal notice | Notice only |
| Chat status card in the origin conversation | Full card, older-version label | Title and **source no longer available** | Generic card **Item unavailable** with no title |
| **Continue** card | Normal | Title and notice | Removed from the list |
| Inbox item | Normal | Title and notice | Removed |
| Search results and previews (conversation search, Inbox search) | Normal snippet | No snippet; title only | Not returned |
| Cached previews (Office→PDF cache, thumbnails, offline caches) | Kept | Invalidated; regenerated only after access is restored | Invalidated |
| Exports stored in AVEN | Downloadable, labeled with source revision | Download blocked; file kept for audit per retention | Download blocked |
| Copies already downloaded | Outside AVEN; each file carries its source revision, export time and a notice that AVEN access may change | AVEN cannot recall them; the export history records that a copy left AVEN | Same |

Every surface asks the server before rendering protected content; no surface relies on a client cache for permission. This extends the U2 rule that hides affected downloads while access is checked ([implemented §7](../aven-coworker-implemented-capabilities.md#7-run-the-offline-learning-resource-study)).

## 3. Experience A — Continue on another device

### 3.1 Journey

1. **Laptop, 9:10.** The user is in Chat on *Cell biology — week 6* and asks Coworker to prepare a review of the light reactions (Experience B). They accept the brief. Coworker shows **Queued — I’ll keep working after you close this.**
2. **Laptop closed, 9:15.** The run continues on the server under its lease, because turns and runs do not depend on the browser ([`unified_ws.py:488-491`](../../../deeptutor/api/routers/unified_ws.py)). If the run needs input, it raises **Needs your input**.
3. **Phone, 12:40.** The user signs in on phone web. They can reach the same place four ways:
   - **Chat home → Continue**: a card lists the last three resume targets for this account and workspace, for example *Light reactions review — Ready to review*.
   - **Inbox → Ready**: the item opens the result.
   - **A notification** (when GAP-40 exists): the link opens the item after sign-in and an access check.
   - **Outputs** on the work item: the latest result revision.
4. **Phone.** The user reads the result, answers two retrieval questions, and selects **Ask for changes: more on the electron transport chain**. That revision starts a new run.
5. **Another browser, evening.** The user opens the laptop again. Chat shows a banner in *Cell biology — week 6*: **Your review was updated on another device — view revision 2.** The work item shows the revision history from both devices.

### 3.2 What follows the user, and what stays on one device

| Item | Follows through the service | Stays on the device or host | Today |
|---|---|---|---|
| Account, workspace | Yes, after sign-in. The resume target stores the workspace, so a bare link restores it. | — | Workspace is only in the URL ([`workspace-scope.ts`](../../../web/lib/workspace-scope.ts)) |
| Conversation and turns | Yes. Replay by `seq`. | — | Product ([`TurnRuntimeClient.ts`](../../../web/features/chat/transport/TurnRuntimeClient.ts)) |
| Message anchor and scroll position | The anchor (message id) follows. Scroll is recomputed from the anchor. | Pixel scroll | No anchor today |
| Relevant context | The pinned source ids and revisions in the scope | — | Proposed |
| Work item, decision, question, checkpoint | Yes | — | Closed evaluation for work items and decisions |
| Result revision, exports | Yes, with an access check on each open | — | Proposed |
| Unsent chat or Coworker draft | **No, by default.** A per-draft **Save to this conversation** is a decision ([D-3](#12-decisions-that-need-more-evidence)). | IndexedDB (chat) or memory (Coworker) | [`workspace-drafts.ts`](../../../web/lib/workspace-drafts.ts) |
| Uncertain send or command | The command id and its server receipt follow. Text stays local. | Payload text | sessionStorage or localStorage today |
| Local CLI session, local files | Status and the result manifest follow | Process, credentials, working directory | Host-local ([§8](#8-experience-f--delegate-to-a-cli-the-person-already-uses)) |
| Provider session (for example a CLI login) | Status only | The login | Host-local |

### 3.3 The resume target

Step 1b uses AVEN's current turn, responsibility, decision and study-review owners to populate the Chat home list. Saving a place is an explicit action. In Chat it uses the saved message at the current reading position and the current branch. In Coworker it saves the visible reply and reopens Coworker. In a study review, the learner can keep Recap, Worked example, Practice or Checks from that revision. The list shows current work alongside kept places from older review revisions. A result open from an ordinary Chat or Inbox link starts at the result overview. Continue and device links with a saved section open and focus that section. [Step 1b implementation contract](coworker-implementation-plan.md#step-1b--continue).

A resume target is created or updated by the server when one of these happens: a work item is accepted, a run changes user-visible state, a decision or question opens, a result revision is created, or the user explicitly selects **Keep my place**. It contains:

- account, workspace, kind (`conversation | work_item | decision | question | result | offer`), object id, revision;
- an optional message anchor, an optional view (`overview | activity | outputs | result:<section-id>`) and an `updated_at`;
- **no message text and no draft text.**

The **Continue** card shows up to three targets: title, state chip, source label, “updated 12:31 on another device” when it changed elsewhere, and one primary action (**Open**, **Answer**, **Review**). Opening a target revalidates access. If revalidation fails, the card explains why (§3.4) and offers the recovery.

Step 1b shows the saved section or message and the actual activity date. It uses an update notice when a newer review revision exists. Named device attribution needs a device history and remains a later capability. The list refreshes while visible. A live or parked turn uses the existing replay once a visible Chat learns about it through a scoped activity read.

### 3.4 Edge cases

| Case | What the user sees | Behavior | Reuse |
|---|---|---|---|
| **Unsent draft on the laptop** | On the phone: nothing, by design. On the laptop: the draft is still there. | Drafts are device-local. | [`workspace-drafts.ts`](../../../web/lib/workspace-drafts.ts) |
| **A request AVEN saved, but the response was lost** | Laptop: **We couldn’t confirm this was sent.** Phone (same account): **1 request to check** with the item title only. | AVEN holds a reservation or receipt for the submission or command id, so any device can discover and resolve it: the message appears in the conversation, or the receipt opens the work item. | `client_submission_id` reservation ([`service.py:205-221`](../../../deeptutor/app/service.py)); command receipts ([`ledger.py:1418-1457`](../../../deeptutor/services/responsibility/ledger.py)) |
| **A request that never reached AVEN** | Laptop only: **Not sent — Resend** with the text restored. Phone: nothing. | No reservation exists, so no other device can know about it. Recovery happens on the originating device from its retained submission. If the originating device is lost, the request is lost; nothing is shown elsewhere as pending. | [`retained-input.ts`](../../../web/features/chat/model/retained-input.ts), [`failed-submissions.ts`](../../../web/lib/failed-submissions.ts) |
| **An acceptance whose receipt is unknown** | Both devices: **Outcome unknown — Check saved result.** | Receipt lookup by the original id works from any device (new listing by principal). A replacement acceptance is held until the original resolves. | [`ledger.py:1418-1457`](../../../deeptutor/services/responsibility/ledger.py) |
| **Two devices edit the same work item** | The second device: **This changed on another device. Load latest version — your edits are kept.** | `expected_scope_version` conflict, unchanged | [`lifecycle.py:193-200`](../../../deeptutor/services/responsibility/lifecycle.py) |
| **Two devices send in one conversation** | The second device: **Another device is replying here. Your message is kept — send when it finishes.** | Retryable `busy`; the text stays retained. Proposed: the idle tab subscribes to the session so it sees the other turn live. | [`unified_ws.py:296-313`](../../../deeptutor/api/routers/unified_ws.py) |
| **Two devices answer one question** | The second answer: **Already answered on another device: “Chapter 3 only”.** | First answer wins; idempotent consumption | Parked `ask_user` pattern |
| **Two devices edit one result** | **Revision 4 was saved on another device. Compare, or keep yours as revision 5.** | Revision token on the result; no silent overwrite | Unlike Co-writer today ([`co_writer.py:846`](../../../deeptutor/api/routers/co_writer.py)) |
| **Expired access** | **Your session ended. Sign in to continue to *Light reactions review*.** | Login keeps `next` (the resume target link). In-memory text is lost, so drafts must be in IndexedDB before redirecting. Responsibility proofs bind the token, so old confirmations are refused after sign-in. | [`client.ts:38-46`](../../../web/shared/api/client.ts), [`container.py:77-113`](../../../deeptutor/app/container.py) |
| **Access revoked or workspace removed** | **You no longer have access to this item.** No title or content is shown. | Hidden on every device and every surface at the next request (§2.5) | Existing access-lost handling |
| **The source changed after acceptance** | **Based on an older version of the lesson (revision 3; current is 4). Prepare a new review / Keep this one.** | Pinned source revision; the result stays visible with the older-version label; a new review is a revision of the work item (§2.5) | Reading revisions ([`reading/store.py`](../../../deeptutor/reading/store.py)) |
| **The source was withdrawn or the user’s permission to it was revoked** | Title and status only: **A source for this review is no longer available to you.** Excerpts, recap text, questions and exports are hidden. | Protected and derived content is hidden until the current policy resolves access (§2.5) | U2 withdrawal pattern |
| **Access changed after drafting, before publication** | **Blocked — access to the source changed before this review was finished.** | The draft is sealed, never shown, and discarded when the policy resolves (§4.3a) | Proposed |
| **Execution host offline** | **Waiting for *Asha’s laptop* to come online. Nothing has run since 12:02.** | No fallback to another host or account (§8) | Proposed |
| **The backend itself runs on the laptop** | On the phone: **AVEN on *Asha’s laptop* isn’t reachable.** | A self-hosted backend that sleeps cannot serve the phone. Turns lose their lease and are reclaimed as failed ([`service.py:604-660`](../../../deeptutor/app/service.py)). Recommend a hosted deployment for continuity. | Device handoff link (no `next` today) |

### 3.5 Permissions

Resume targets are private to the account and workspace. Guardians and educators never see another user’s resume targets. A device-PIN learner session sees only learner-route items (§9).

### 3.6 Accessibility

- The Continue card is a list with one heading and one primary action per item.
- The banner “updated on another device” is announced politely (`aria-live="polite"`) once, not on every poll.
- Focus moves to the anchored message or section after opening a target.

### 3.7 Acceptance

1. **Pending.** restart and exact browser paths have separate evidence. Complete the combined four-entry and handset journey. Accept on the laptop, close it, restart the run executor once, and open the phone. The phone shows the same result revision, through all four entry points.
2. **Pending.** original receipt lookup is implemented. Complete the packaged lost-response case across both browsers. Lose the acceptance response on the laptop. The phone resolves it with **Check saved result** to the same work item. No duplicate is created.
3. **✓ Done.** packaged idle replay and held-send coverage in the web tests. Open the conversation on two browsers and start a turn on one. The other shows it live, and its own send is held, not lost.
4. **Pending.** exact sign-in return is checked. Verify the expired confirmation in that same journey. Expire the token during the phone visit. After sign-in, the user lands on the same item, and an old confirmation is refused.
5. **Pending.** scoped reads and outsider denial are checked. Verify revocation on both browsers in one run. Revoke workspace access. Both devices hide the item on the next request.
6. **Pending.** both packaged viewports passed. The physical phone check for Continue remains open. Test at 360 × 640 and 1280 × 800 web viewports, then on a physical phone (still outstanding in the current evidence).

## 4. Experience B — Prepare a study review from one session (first milestone)

### 4.1 Entry points

- **In Chat or Coworker:** **Prepare a review of this** on a completed reply, or typed: “Help me review this later.”
- **From a Mastery objective:** **Prepare a review** next to a due objective.
- **From Reading:** **Review what I read** on a material.
- **From an accepted offer** (Experience C).

### 4.2 Source picker

The picker opens with the current item preselected and lets the user change it.

| Tab | Lists | Each row shows |
|---|---|---|
| **This conversation** | Messages in the current thread; multi-select | Speaker, time, first line; selected messages are highlighted |
| **Recent conversations** | The last 20 threads in this workspace | Title, last activity |
| **Learning** | Mastery paths and objectives | Objective, mastery level, last evidence date |
| **Reading** | Materials with progress | Title, revision, furthest position |
| **Notes** | Notebook records | Title, type, created date |

Selection is stored as source references, never as copied text: `ChatSelection{session_id, message_ids}`, `{path_id, objective_id, path_revision}`, `{material_id, revision}` or `{notebook_record_id}`. A learner sees only assigned or learner-owned material ([`learning_access.py:117-147`](../../../deeptutor/multi_user/learning_access.py)).

### 4.3 The brief the user accepts

| Field | Example | Editable |
|---|---|---|
| Title | Review: light reactions | Yes |
| Source | 4 messages from *Cell biology — week 6*, 9:02–9:08 today; Reading *OpenStax 8.2*, revision 3 | Yes (picker) |
| What you’ll get | A short recap (about 300 words), 5 retrieval questions with answers hidden, 1 worked example | Length and question count |
| Format | Text in AVEN. Export later. | — |
| Who sees it | Only you | Fixed for this kind |
| Uses | AVEN’s model for this workspace; estimated about 1 minute; counts toward your usage | — |
| Completion criteria | Every claim cites the source. Questions cover the selected messages. Nothing outside the source. | Add or edit up to 20 |
| When it’s done | Appears in Inbox → Ready and in this conversation | — |

Primary action: **Prepare review**. Secondary: **Edit**, **Cancel**. The review form reuses the current scope form with numbered criteria and its limits ([`ResponsibilityForm.tsx`](../../../web/features/responsibilities/ResponsibilityForm.tsx)).

### 4.3a The accepted brief is an enforced boundary

The brief is not only what the user reads. On acceptance the server builds a **run envelope** that the executor must obey, and checks it again at every read and at publication.

| Envelope field | First milestone value | Enforced where |
|---|---|---|
| Sources | Exactly one selected source reference with its revision and digest (one conversation selection, or one Mastery objective, or one reading material revision) | Every source read goes through the envelope; any other read is refused and logged |
| Tools | An explicit allowlist: read the pinned source, generate text, structure questions | The executor composes the tool list itself in exclusive mode. Ordinary per-turn composition adds always-on tools (`write_memory`, `learning_update`, `web_fetch`, `github`, `ask_user`, `cron`; [`tool_composition.py:180-200`](../../../deeptutor/agents/_shared/tool_composition.py)), so those are suppressed explicitly |
| Operations | Write one private result to this work item. No memory writes, no learning-record writes, no messages, no schedules, no web | Owner refuses any other write from the run |
| Output audience | The owner only | Publication checks the audience against the current owner and workspace |
| Limits | Attempts, time, usage | Owner accounting |

**Access checks.** At admission, at claim, at each source read and at publication. If access changes after drafting but before publication, the draft is sealed: it is not published, not shown and not cached. The work item shows **Blocked — access to the source changed before this review was finished.** If access returns within the run’s deadline, a fresh publication check publishes it; otherwise the draft is discarded and the owner can **Pick another source** or **Cancel**.

### 4.4 Progress

In the conversation a status line updates in place: **Queued → Reading your source → Writing recap → Checking against your source → Ready to review**. The work item’s **Activity** shows each checkpoint with a time. **Add a note** (for example “focus on ATP synthase”) is recorded and applied at the next stage, with a history entry.

### 4.5 Result and closure

The result view shows:

- the recap with inline citation markers that open the exact message or reading location;
- questions with a **Show answer** reveal;
- a **Checks** panel listing each criterion as **Met**, **Not met** or **Couldn’t check**, with a reason;
- the source revision and the time it was read.

Owner choices: **Mark complete** (ready results) or **Accept as partial** (partial results), **Ask for changes** (which creates a revision and a new run), **Export** (§7), **Practice these questions** (opens the adaptive session, §5.3).

### 4.6 Errors and recovery

| Failure | Shown | Recovery |
|---|---|---|
| Source no longer readable at claim time | **Blocked — the selected lesson is no longer available to you.** | Pick another source (revision) or cancel |
| Run interrupted | **Working — resumed after an interruption at 9:14** (Activity shows both attempts) | Automatic from the last verified checkpoint |
| Attempts exhausted | **Couldn’t finish — the model service didn’t respond after 3 tries.** | **Try again** (new run, same revision) |
| A check fails | **Partial result available — 2 of 3 criteria met.** The unmet criterion is named. | **Accept as partial**, **Ask for changes** |
| Budget reached | **Paused — this review reached its usage limit.** | Raise the limit (if allowed) or cancel |
| Admission response lost after AVEN saved it | **Outcome unknown — Check saved result** | Receipt lookup, from any device |
| Admission request never reached AVEN | **Not sent — Try again** on the originating device | Resend with the same command id; nothing appears elsewhere |

### 4.7 Acceptance

These follow the [roadmap exit evidence](recommended-capability-roadmap.md#milestone-1--a-private-study-review-that-finishes-and-follows-you):

- **✓ Done.** one live model run with permitted fixture inputs. One real review is prepared from permitted inputs.
- **Pending.** original-command replay is checked. Run the packaged lost-admission case. A lost admission response is recovered.
- **✓ Done.** saved checkpoint recovery covered by focused tests. One executor restart repeats no completed stage.
- **✓ Done.** named native withdrawal and access tests. A blocked or withdrawn source is reported openly.
- **✓ Done.** same revision opened from Chat and Inbox in independently signed-in browsers. A second browser opens the result.
- **✓ Done.** named API and source checks. A stale or foreign-scope command is refused.
- **Pending.** collect cohort usage and latency. Budget and latency are reported for the named cohort.

## 5. Experience C — Proactive, adaptive learning help

**First release.** Study suggestions come from two checked signals in the adult pilot. The learner can open the exact objective report for a due Mastery review or start Practice on the specific unresolved mistake. People choose timing and sources under **Inbox → Offers → Offer settings**. Chat home and Coworker are quick ways back. Each offer identifies the source, due time and last check. If one selected source cannot be checked, the list identifies it and withholds its offers. The broader guided recap, three-question session, teach-back and later signals below describe the evolution of the experience. [First-offer specification](coworker-implementation-plan.md#step-2a-and-2b--study-suggestions).

### 5.1 Primary example: an offer to review a concept

**Setup (consent).** In **Settings → Coworker → Offers**, or the first time an offer could appear, the user sees:

> **Let Coworker suggest reviews?** Coworker can look at your Mastery reviews and practice mistakes in *this workspace* and suggest a short review when one is due. It won’t message anyone, change your grades, or start work unless you choose to. You can stop this anytime.
> Sources: [x] Mastery reviews [x] Practice mistakes [ ] Reading progress · When: weekdays 3 pm–8 pm · At most 2 suggestions a day
> **Turn on** · **Not now**

The choices are stored as an opt-in record per account, workspace and offer kind, with the selected sources, the time window and the daily cap.

**The offer.** It appears in Chat home and the Coworker panel, and is listed in Inbox → Offers.

> **Ready to review the light reactions?**
> **Why now:** Your Mastery review of *Light-dependent reactions* is due today. Last time you missed 2 of 4 questions on the electron transport chain.
> **Source:** Mastery path *Cell biology*, objective *Light-dependent reactions*, evidence from Tue 18 Nov · **Checked:** 2:58 pm today
> **Recap first** · **Try 3 questions** · **Snooze ▾** (1 hour · this evening · tomorrow) · **Dismiss** · ⋯ (**Stop offers like this**, **That’s not right**)

**Choices and their effects.**

| Choice | Effect | Creates work? | Changes learning records? |
|---|---|---|---|
| **Recap first** | Opens a short recap in a review conversation that cites the objective’s evidence and source material | Interactive turn only | No |
| **Try 3 questions** | Opens the adaptive review session (§5.3) | Interactive turn only | Yes, only the answers the learner submits, recorded like any Mastery practice |
| **Snooze** | Hides it until the chosen time; reshown only if still eligible | No | No |
| **Dismiss** | Hides this offer; the same signal does not reoffer | No | No |
| **Stop offers like this** | Turns this kind off for this workspace; confirmation names the setting to turn it back on | No | No |
| **That’s not right** | Opens the correction sheet (§5.4) | No | No (records a correction) |

The interactive choices run as ordinary chat turns under the learner’s normal policy, or open the existing Mastery review flow directly. They need no background work item and no resume target: the way back is the offer list (Inbox → Offers or the Coworker panel) and the Mastery objective itself. This is why the first offers can ship before background execution (see the [roadmap](recommended-capability-roadmap.md#recommended-order-and-why-it-changed)). **Prepare a review for later** is a third option once Experience B exists. It opens the Experience B brief prefilled with the offer’s source.

### 5.2 Why the offer appeared — the inspectable reason

**Why am I seeing this?** expands to show:

- **Signal:** Mastery review due (scheduler due time 2:00 pm, forgetting risk “high”).
- **Evidence:** 2 incorrect answers on Tue 18 Nov (links to the evidence rows).
- **Rules applied:** inside your 3–8 pm window; first suggestion today (limit 2); not dismissed before.
- **Not used:** reading progress (off in your settings).
- **Last checked:** 2:58 pm. If the source changes before the learner opens the offer, the offer shows **Updated — this is no longer due** and closes.

The data comes from the Mastery queue fields `due_at`, `forgetting_risk`, `reason`, `evidence_id` and `lapse_count` ([`mastery_path.py:332-377`](../../../deeptutor/api/routers/mastery_path.py), [`scheduler.py:404-438`](../../../deeptutor/learning/scheduler.py)).

### 5.3 The adaptive review session

1. **Start with retrieval, not explanation.** Ask one question from the due objective using the existing Mastery question tools.
2. **Adapt to the answer.** Correct and confident → a harder or transfer question. Partly correct → a hint, then a retry. Incorrect → a short worked explanation tied to the cited source, then a near-transfer question.
3. **Adapt to the requested depth.** The learner can say or tap **Shorter**, **Go deeper**, **Use an example**, **Explain it differently**, **Read it to me** (TTS), or **Draw it** (Visualize). Each choice is a turn parameter, and it can be saved as a preference after confirmation (§5.4).
4. **End cleanly.** After 3 questions (or the learner’s choice), show what went well, what is still shaky, and the next due time from the scheduler. Offer **Schedule this again** only as a link to the existing review settings.
5. **Record evidence honestly.** Answers are graded and recorded through the existing Mastery tools, which already separate *practiced with help* from *independently demonstrated* ([`policy.py:110-130`](../../../deeptutor/learning/policy.py)). The offer itself never writes grades.

**What counts as learning evidence**

| Interaction | Effect on the review experience | Effect on learning records |
|---|---|---|
| Learner reads the recap | Counts toward meaningful completion; may shorten today’s session | None |
| Learner answers before any hint or reveal | Next question adapts | Recorded as an independent attempt (eligible for *independently demonstrated*) |
| Learner answers after a hint, a worked example or **Show answer** | Next question adapts | Recorded with `hints_used` / not independent: at most *practiced with help* |
| Learner taps **Show answer** without answering | Answer shown; a later unaided check is scheduled through the existing review queue | None for that question |
| **I already know this** | Offer preference only: suppresses offers for this objective for 14 days | None. A mastery change needs the separate, explicit override action, which shows its effect first |
| A later unaided check (scheduled by the queue) | Normal review | Normal independent attempt |

A change to mastery or to an existing assessment always needs its own eligible, explicit action: an independent attempt, the confirmed learner override, or a void request on a specific attempt.

### 5.4 Correcting a wrong inference

**That’s not right** offers:

| Option | Effect |
|---|---|
| **I already know this** | Changes the offer preference only: offers for this objective are suppressed for 14 days. A separate **Update my mastery level** action explains its effect and uses the existing objective override endpoint only if the learner confirms ([`mastery_path.py:691`](../../../deeptutor/api/routers/mastery_path.py)). A quick unaided check is offered as the better way to show it. |
| **That wasn’t my answer** / **That evidence is wrong** | Opens the evidence row with **Ask to void this attempt**. Voiding uses the existing `assessment.voided` path, so history is kept. |
| **Wrong topic** | Records the correction against the offer. Offers of this signal type for this objective pause until the next new evidence. |
| **Not at this time** | Opens the time-window settings |
| **Explain it a different way next time** | Saves an explanation preference to general memory after showing the exact text |

Every correction is listed in **Settings → Coworker → Offer history** with **Undo**.

### 5.5 Journey catalogue (prioritized)

The columns are: the permitted signal (as stored today), the user value, timing, quiet behavior, the resulting action, and the way back. **Signal availability**: A = available in the inspected code, P = partly available, N = needs new data.

| Priority | Journey | Permitted signal | Value | Timing | Quiet behavior | Resulting action | Way back |
|---|---|---|---|---|---|---|---|
| **1** | Spaced review of a due concept | Mastery `review_queue` item due (A) | Retention at the right time | Inside the learner’s window, at most daily per objective | Not shown outside the window; folded into the daily brief | Recap, questions, snooze, dismiss | Offer → review conversation; Mastery objective |
| **2** | Recurring mistake | Mastery `error_records` active or retrying, `consecutive_wrong ≥ 2`; Practice `lapses ≥ 2` (A) | Fixes a misconception before it hardens | After the second miss, not during the same session | One per misconception per 3 days | Targeted explanation, then contrasting questions | Mistake entry; review conversation |
| **3** | Pick up an interrupted session | Mastery interaction `awaiting_input`; a parked `waiting_input` turn (A) | Continuity | Next visit to AVEN, or the next window | Never an out-of-app notice for this kind | **Continue where you left off** opens the exact question or turn | Conversation at the anchor |
| **4** | Practice mistakes due | Practice `due` or `overdue` (A) | Retrieval of past mistakes | Inside the window | Merged with journey 1 if the same objective | Practice queue filtered to due | Practice page |
| **5** | Revised course material | Reading web revision > the learner’s last read; course resource added (P) | Avoids studying stale content | When the change is seen by the evaluator | Daily brief only | **See what changed** diff, then optional review | Reading material at the changed section |
| **6** | Different explanation format | `objective.explained` followed by an incorrect attempt (A) | Accessibility, understanding | During or right after the session | In-session only | Offer a diagram, worked example or narrated version | Same conversation |
| **7** | Missed lesson | Uncovered syllabus unit (P, learner-maintained); class dates (N) | Catch-up | After the scheduled date (needs dates) | Brief only until dates exist | Short catch-up plan with sources | Course page |
| **8** | Exam preparation | Learner-declared exam date (N) | Planned revision | Countdown milestones the learner sets | Learner-set cadence only | Study plan work item (Experience B pattern) | Plan work item |
| **9** | Study planning | Learner-declared goal and weekly time (N); Mastery coverage (A) | Realistic plan | Weekly, at the learner’s chosen time | Skipped if no study time is set | Weekly plan draft for approval | Plan work item |
| **10** | A question worth investigating | A turn where the learner asked an unresolved question (P: lesson summary “unanswered”) | Curiosity, depth | End of the session | In-session only | **Research this later** opens the Experience D brief | Research work item |
| **11** | Follow up on a lesson objective (educator) | Class-level objective mastery from shared reports (N: enforced role) | Teaching follow-up | After a class, at the educator’s chosen time | Educator brief only | Draft a follow-up activity for the educator to review | Class workspace |
| **12** | Prepare for a meeting (professional) | A conversation or notes the user names; an opted-in calendar (N) | Readiness | Before the meeting, at the user’s lead time | Brief only | Prep brief (Experience D pattern) | Brief result |
| **13** | Track an open decision (professional) | A decision the user saved as a work item (P) | Nothing slips | When the user’s chosen check date arrives | Brief only | **Still open?** with options to close, update or snooze | Work item |
| **14** | Draft a progress brief (professional, educator) | Work items and results in the workspace (P) | Reporting with sources | On request, or on the user’s schedule | Draft only; never sent | Brief result for review, then export | Result |

### 5.6 Four ways help can start

| Start | Consent | Evidence used | Dedupe key | Work or suppression | Result | Delivery |
|---|---|---|---|---|---|---|
| **Direct request** (“review this later”) | The accepted brief | The selected sources | Submission id | Admitted under the brief | Result revision | In the conversation and Inbox → Ready |
| **Saved routine** (“every Sunday, plan my week”) | Routine grant: time, zone, quiet hours, cap, expiry | The sources named in the grant | `(grant, scheduled slot)` | An occurrence is admitted or suppressed with a reason | Result revision per occurrence | Inbox → Ready; brief; push if enabled |
| **Approved source event** (“when the course notes change”) | Source grant naming the event type | The event id and source revision | `(grant, source, event id)` | Admitted or dropped with a reason | Offer or result | Offer card; brief |
| **Read-only suggestion** (offers in §5.1) | Opt-in per kind | Store reads only, no model call to decide | `(account, workspace, kind, signal ref, signal revision)` | Offer `proposed` or `suppressed` with a reason | Offer only; work only if accepted | Offer card, Inbox → Offers, daily brief |

**Trace for a read-only suggestion.**

1. **Opt-in.** The opt-in record is checked.
2. **Scope.** The evaluator enters the account and workspace scope, with the learner policy if one applies.
3. **Read signals.** It reads the ranked signals from the stores.
4. **Dedupe.** It builds the dedupe key and checks it.
5. **Gate.** It checks quiet hours, the daily cap and freshness.
6. **Record.** It writes the offer as `proposed`, or as `suppressed` with a reason.
7. **Show.** The client shows it at the next visit or poll.
8. **Choose.** The user picks a choice. Each choice writes an offer event.
9. **Accept.** Accepting opens an interactive turn, or an Experience B brief prefilled with the source.

Nothing in steps 1–8 calls a model, writes learning records, or contacts anyone. [Gap GAP-46](agent-capability-gap-analysis.md#44-new-gaps-from-this-pass).

#### The scope of each control

The confirmation and history row name the record being changed and, when applicable, its next eligible time.

| Control | What it changes | What the learner sees next |
|---|---|---|
| **Snooze** | Timing of one offer | The same offer in Snoozed with a local return time. It appears again when the time and source checks allow it. |
| **Dismiss** | Visibility of one signal occurrence | The disposition in Offer history. A new occurrence can qualify independently. |
| **Correct this suggestion** | A preference about the current objective or evidence | The chosen correction, its scope, and Undo. A subsequent suggestion respects it. A grade change uses the native evidence flow. |
| **Stop suggestions from this source** | Consent for one source kind in the current workspace | The source unticked in Offer settings. The learner can select it again. |
| **Turn off study suggestions** | Evaluation consent for this workspace | The saved preferences and a way to turn evaluation back on. |
| **Mute alerts** | A delivery channel and optional end time when notification delivery is available | In-app activity and an alert setting that names exactly which delivery is muted. |
| **Pause routine** | Future occurrences of a named approved routine when routines are available | A paused schedule and the next date on Resume. Work already underway has its own status and controls. |

A daily brief can say **Mastery and Practice checked at 4:52 pm. Reading could not be checked.** A learner with twelve minutes can choose one six-minute due review and one unresolved mistake, swap either, or leave early. Each item shows its queue and reason for priority. If a selected source disappears before the learner opens it, the plan keeps the rest and marks that item unavailable. The brief and time-boxed plan are later milestones.

### 5.7 Measuring usefulness

| Measure | Definition | Target for the pilot (decision D-6) |
|---|---|---|
| **Acceptance rate** | Offers accepted ÷ offers shown | Report; no target before shadow data |
| **Meaningful completion** | Accepted offers where the learner answered at least 2 questions or read the recap to the end | ≥ 50% of accepted |
| **Learning effect** | **Unaided recall** on a later scheduled check (independent attempts only) for offered vs. unoffered due objectives, with a randomized holdout | Positive at pilot scale |
| **Help dependence** | Share of correct answers that needed a hint or reveal, per learner over time | Decreasing |
| **Interruption cost** | Dismissals, **Stop offers like this**, and “not at this time” corrections ÷ shown | ≤ 20% dismissed; stop rate tracked weekly |
| **False interruption** | Shown offers the learner labeled wrong topic or already known | ≤ 10% |
| **Missed opportunity** | Due objectives with no offer and no self-started review within 48 h (sampled) | Report |
| **Study completion** | Due reviews completed within 24 h of the due time, before and after opt-in | Increase |
| **Time to return** | Time from offer shown to the learner opening it | Report |
| **Suppression mix** | Counts by reason (quiet, cap, duplicate, stale, opt-in off, access lost) | Report; no unexplained suppressions |

The pilot runs in **shadow mode** first: offers are computed and stored but not shown. Shadow mode can validate **eligibility and timing** only: label a sample for relevance and timing and compare with what learners did themselves. **Learner response and retention** need a visible pilot with a holdout group; they cannot be measured in shadow mode.

### 5.8 Cohort rules for offers

See [§9](#9-permissions-by-cohort). In short:

- Learner-policy accounts get offers only for kinds a guardian or admin enabled. Those offers use learner-owned or assigned sources only, appear in-app only, and the reason panel uses age-appropriate wording.
- Guardians see that offers exist and how many were completed, not their content.
- Educators see nothing personal unless the learner shares it or class policy requires it.

### 5.9 Accessibility

- An offer is a region with a heading. Choices are buttons with full labels (“Snooze until 6 pm”), and the reason disclosure is a button with `aria-expanded`.
- The adaptive session works by keyboard and screen reader. **Show answer** never moves focus unexpectedly. Timed questions are not used.
- **Read it to me** uses existing TTS, and the transcript is always shown.

### 5.10 Acceptance

1. **✓ Done.** scoped replay and dedupe tests. Replaying the same Mastery due signal produces one offer.
2. **✓ Done.** offer actions do not write practice results, create work or dispatch messages. Snooze and dismiss create zero practice results, zero work items and zero messages.
3. **✓ Done.** stored reasons and the visible pilot history. A quiet-hours or cap suppression is recorded with its reason and visible in offer history.
4. **✓ Done.** correction changes future offers. Assessment records remain with Mastery and Practice. A correction changes later offers. The original evidence row stays in history, with a void flag only if the learner voided it.
5. **Pending.** guardian opt-in and revocation route needs policy and implementation. A guardian disabling the kind stops evaluation for that learner and hides open offers on both devices at the next request.
6. **Pending.** the current pilot blocks restricted learners. Verify assigned-material-only behavior when a learner route is approved. A learner account cannot get an offer from unassigned material.

### 5.11 Expansions after the first offers

These reuse the same consent, evidence and return rules. They are candidates after interactive offers and the first study review prove useful. [Gap GAP-49–51, GAP-43](agent-capability-gap-analysis.md#44-new-gaps-from-this-pass).

| Capability | Experience | Evidence and reuse |
|---|---|---|
| **Teach-back with a later check** | After a recap, Coworker asks the learner to explain the concept in their own words or apply it to a new example. It records whether help was needed. The existing review queue offers a later **unaided** check. | Qualitative evidence with `hints_used` already exists in Mastery evidence; the later check is a normal independent attempt |
| **Show what changed and what it affects** | When an opted-in source changes, show the changed passages and the study cards, claims or slides that depend on them. Offer **Revise affected sections**. The owner inspects and approves a new result revision. | Reading revisions; claim and source anchors in the result document (GAP-47) |
| **Plan around the time I have** | “I have 12 minutes”: suggest a small plan from this workspace’s due reviews, open work and user-entered deadlines, explain the order, and let the person skip, swap or postpone each item. Gives the daily brief a useful action. | Mastery and Practice queues; work items; user-entered deadlines (GAP-48) |
| **Hand a question to a person** | A learner or professional sends a tightly scoped help packet to an educator, tutor or colleague. A preview shows exactly the question, attempts and source excerpts the recipient will see. The original conversation stays private by default. The response links back to the open work. | Exact review pattern for audience and content; delivery receipts (GAP-40) |

## 6. Experience D — Research a concern from an earlier conversation

### 6.1 Journey

1. **Phone, 1:20 pm.** The user tells Coworker: “We discussed this topic this morning. I was worried about X because of the work I’m doing. Research it and let me know.”
2. **Coworker identifies the context.** It searches this workspace’s conversations from today and proposes: **Is this the conversation?** *Grant proposal — methods, 9:40–10:15* (3 matches for “X”). The user can pick another thread, add notes or a notebook record, or add learning material. The picker is the §4.2 source picker.
3. **Coworker drafts the brief** (§6.2). The user edits it and selects **Start research**.
4. **The work continues** while the phone is locked. It asks for input only when a rule in the brief requires it (§6.4).
5. **Laptop, 4:00 pm.** Inbox → Ready: *Research: sample-size risk for X — Partial result available (2 of 3 questions answered)*. The user opens the result, reviews the claims and conflicts, and selects **Back to the conversation**. The original thread opens at the 9:52 message, with a link card for the result.

### 6.2 The accepted research brief

| Field | Content | Source |
|---|---|---|
| **Question** | “Is a 40-participant pilot enough to detect the effect we discussed for X?” | Drafted from the request; editable |
| **Why it matters** | “You said at 9:52: *worried the reviewers will say the pilot is underpowered*.” | Quoted from the selected message, with a link |
| **Context included** | Messages 9:40–10:15 of *Grant proposal — methods* (6 messages); note *Pilot design v2* | Source references only |
| **Context excluded** | Everything else in the workspace; other conversations | Shown explicitly |
| **What would settle it** | A cited minimum sample estimate for comparable designs, or evidence that no estimate applies | Editable criterion |
| **Sources allowed** | Web search (if enabled for this account), knowledge base *Methods library*, the selected note | Toggle each |
| **Sources not allowed** | Email, calendar, files outside the selected note | Fixed for this kind |
| **Ask me before** | Spending more than the estimate; using a paid source; widening scope beyond the question | Editable |
| **Budget and time** | Estimated 6–10 minutes; usage limit shown | — |
| **Result** | A research brief with claims, citations, conflicts and open questions; private to you | — |

### 6.3 What is missing in the evidence, and what the job is trying to prove

The result has a fixed **Evidence status** section:

- **Answered:** each criterion that met its bar, with claims and citations.
- **Conflicting:** claims with sources that disagree. Both sides are shown, with dates and the reason the sources might differ.
- **Couldn’t check:** sources that were unreadable, paywalled or withdrawn, each with the reason.
- **Still open:** what would settle the remaining criterion, and a suggested next step.

### 6.4 When the job asks for input

The job raises **Needs your input** only when one of these happens:

- An **Ask me before** rule is reached.
- Two plausible interpretations of the question would lead to different research (it shows both and asks the user to choose).
- A source requires sign-in.
- The question cannot be answered from the allowed sources (it offers to widen the sources or finish as partial).

The question shows the choices and a default with a deadline. For example: **If you don’t answer by 6 pm, I’ll finish with what I have.** The answer is accepted once, from any device.

### 6.5 Execution, recovery and return

- **Stages** reuse Deep Research: rephrase → decompose → research per block → report. The confirmed outline is the plan. Each completed block is a checkpoint (new; today there is no checkpoint, per [`pipeline.py`](../../../deeptutor/agents/research/pipeline.py)).
- **Interruption.** After an executor restart, completed blocks are kept and the interrupted block reruns. Activity shows **Resumed at block 3 of 5**.
- **Citations** keep their `CIT-*` ids across the resume ([`citation_manager.py`](../../../deeptutor/agents/research/utils/citation_manager.py)), and each claim in the result references them.
- **Return.** The originating conversation gets a compact card: **Research ready — Partial result available · open result**. The card is created from the persisted origin, not from client memory.

### 6.6 Errors

| Failure | Shown | Recovery |
|---|---|---|
| The selected conversation was deleted after acceptance | **Blocked — the source conversation is no longer available.** | Continue without it (revision) or cancel |
| Web search disabled by policy mid-run | **Paused — web search is no longer allowed for this account.** | Continue with the remaining sources (revision) or cancel |
| All sources unreachable | **Couldn’t finish — none of the allowed sources could be read.** with a list | Retry later, add sources |
| A finished result has no supported claims | **Couldn’t finish — no supported answer was found.** (never shown as a success) | Revise the question |

### 6.7 Acceptance

1. **Pending.** The brief includes only the selected passages, and the result cites them by message id.
2. **Pending.** A simulated unreadable source appears under **Couldn’t check**.
3. **Pending.** A restart resumes without repeating completed blocks, and the citation ids are stable.
4. **Pending.** Two conflicting sources are shown as a conflict, not merged.
5. **Pending.** **Back to the conversation** works after a reload and on another browser.

## 7. Experience E — One result, many formats

### 7.1 The canonical result

One result per work item revision. It is editable and revisioned. It is stored as structured blocks (generalizing the Book engine’s typed blocks, source anchors and revision token, [`book/models.py`](../../../deeptutor/book/models.py)):

| Element | Stable identity | Preserved in every export |
|---|---|---|
| Section and heading | `section_id` | Yes |
| Paragraph | `block_id` | Yes (faithful formats) |
| Claim | `claim_id` with citation ids | Yes; condensed editions show which claims were kept |
| Number or value | `value_id`, unit, source citation | Yes, exactly |
| Table | `table_id`, columns, rows, caption | Yes; a large table may become an appendix in decks |
| Citation | `CIT-*` id, source reference, retrieval date | Yes |
| Media reference | `media_id`, alt text, credit, source | Yes, or listed if a format omits it |
| Revision | `result_id`, `revision`, author (person or Coworker), time | In the file metadata |

**Editing.** The user edits in AVEN. Saving creates a new revision with a revision-token check (§3.4). Coworker edits are proposed as a diff the user accepts. A claim edit that removes its citation is flagged **Unsupported**.

### 7.2 Export the approved version

On the result, select **Export** to open a sheet:

- **Version:** Revision 3 (approved 3:42 pm) ▾
- **Format:** PDF · Word (editable DOCX) · Slides (PPTX) · Handout · Infographic · Markdown
- For PDF and DOCX: **Faithful copy of revision 3 — all sections, claims, tables and citations.**
- For slides, handout and infographic: **This format condenses the content. Review the edition before exporting.** (§7.3)
- Options: page size, include citations as footnotes or endnotes, include appendix tables, language.
- **Export** → a render job card: **Rendering PDF… → Ready · Download · Preview**.

Renderers are deterministic server code that reads the stored revision. They do not use model-written sandbox code. That removes today’s dependence on the client-sent markdown for DOCX ([`co_writer.py:813-827`](../../../deeptutor/api/routers/co_writer.py)) and on model-written PDF and PPTX skills ([`skills/builtin`](../../../deeptutor/skills/builtin)).

### 7.3 Editions for formats that condense

1. **Coworker proposes an edition**, for example a 10-slide deck from revision 3: an outline of slides with the claims and values each one carries.
2. **The coverage panel** shows: **Included 14 of 22 claims, 6 of 6 key numbers, 2 of 3 tables (1 moved to appendix). Not included: [list].** Any rewording is shown as original → edition text.
3. The user edits the slide outline, restores omitted claims, and selects **Approve edition**.
4. The approved edition is stored as `edition_id` (revision-bound) and rendered. Changing the layout or template re-renders the same edition. Changing content creates a new edition revision.

### 7.4 Phone preview

- PDF previews open in the browser viewer. DOCX and PPTX use the existing Office→PDF preview where LibreOffice is available ([`office_preview.py`](../../../deeptutor/services/office_preview.py)). Otherwise the preview shows **Preview not available on this server — download to open.**
- The result itself is the primary phone reading view: a single column, with tables that scroll horizontally inside their own region, and citations as expandable footnotes.

### 7.5 Failures and retries

| Failure | Shown | Recovery |
|---|---|---|
| Renderer error | **Couldn’t create the PDF (table 2 is too wide for A4).** | **Try again** with landscape, or move the table to the appendix. The research is not repeated. |
| Renderer timeout or worker restart | **Still rendering…** then **Retrying** | Idempotent job key `(revision, format, options)`; a duplicate request returns the same job |
| Image unavailable | **1 image couldn’t be included** — listed in the export notes | Export continues; the alt text is used |
| File too large | **This file is over the 25 MB limit.** | Lower image quality or split the appendix |

### 7.6 Source withdrawal and older versions

- **Older versions** stay listed under **Versions**. Each export is labeled with its revision and is downloadable as long as access and policy allow.
- **Updated, withdrawn and revoked sources follow §2.5 on every route.** An updated source leaves the result and its exports available with an older-version label. A withdrawn source or revoked permission hides protected excerpts and derived content, and blocks downloads of AVEN-held exports that embed it, until the current policy resolves access. The U2 withdrawal pattern already blocks downloads of withdrawn artifacts.
- **Previously downloaded copies** have their own lifecycle. AVEN cannot recall them. Each exported file carries its result revision, source revisions, export time and a short notice that access in AVEN may change. Export history records each download.
- **Decision D-7** is narrowed to one question: whether an institution may allow downloads to continue after a withdrawal (for example, for licensed material that remains licensed to the learner).

### 7.7 Accessibility

- PDFs are tagged, with a reading order, headings, alt text and table headers. Language metadata is set.
- DOCX uses real heading styles and table header rows.
- Slides have titles, reading order and speaker notes carrying the omitted detail.
- An automated check runs per render (heading structure, alt text present, contrast for templates) and reports **Accessibility checks: 2 warnings** with details.

### 7.8 Acceptance

1. **Pending.** Edit once. Export PDF and DOCX from that revision. Every claim id, number and citation appears in both, and the metadata names the revision.
2. **Pending.** Create a PPTX edition. Its coverage list matches what the deck contains.
3. **Pending.** Fail a render, then retry. The research run count is unchanged.
4. **Pending.** Withdraw a source. Older exports follow the chosen policy on every route (Outputs, Inbox, conversation card).
5. **Pending.** Preview on a 360 px viewport with no horizontal page scroll.

## 8. Experience F — Delegate to a CLI the person already uses

### 8.1 Precondition

GAP-45 must be fixed first. Today, local CLIs run with the AVEN server OS user’s environment and logins. Their default permission modes are autonomous. Any non-learner account can create a connection ([gap §2.5](agent-capability-gap-analysis.md#25-my-agents-and-external-cli-runtimes)). The experience below assumes:

- in a multi-user deployment, execution of a CLI under the shared AVEN server identity is **disabled by default**, and the gate is enforced at execution, not only at connection creation. Both the My Agents message route and the chat consultation tool call the backend ([`subagents.py:178`](../../../deeptutor/api/routers/subagents.py), [`tools.py:167`](../../../deeptutor/capabilities/subagent/tools.py)), so both pass through the same execution gate;
- an admin entitlement alone does not enable a local CLI for another account, because the run would still use the shared OS identity, environment and CLI logins. A runner is enabled only after per-user isolation is qualified (a separate OS user or container, a scrubbed environment and a credential home owned by that person);
- each run has a timeout and an independently verified stop: the whole process group is stopped, and AVEN confirms that no process in the group remains before showing **Stopped**.

### 8.2 Three separate facts, shown separately

| Fact | How AVEN learns it | Shown as |
|---|---|---|
| **The adapter is in AVEN** | The registry at a given AVEN version | **Supported by AVEN: Codex CLI (adapter v1)** |
| **The CLI is installed on this host** | A host probe: path and `--version`, checked against a minimum version | **Installed on *Asha’s laptop*: codex 0.x.y** or **Needs update** |
| **A usable account is signed in** | An adapter-specific status probe, giving an account fingerprint (for example an email hash or org id) | **Signed in as a…@example.com (personal)** or **Not signed in** |

The connection is usable only when all three are true, and only for the AVEN account that registered the host.

### 8.3 Host placement

| Placement | Who owns the login | When it fits | Continuity |
|---|---|---|---|
| **Personal host running AVEN** (self-hosted, single user) | The same person | First qualified path | The phone needs a hosted AVEN or a reachable origin (§3.4) |
| **Personal host with an AVEN host agent** (proposed) | The person, on their own machine; the agent connects outward to hosted AVEN | Professionals with a hosted AVEN account | Status follows the user. The run needs the host awake. |
| **Approved cloud environment** | A login provisioned for that environment by the person or institution | Teams and institutions | Status follows the user. The host is always on. |
| **Shared AVEN server host** | The server OS user | **Not permitted** for other accounts after GAP-45 | — |

### 8.4 Connect a CLI

**My Agents → Connect → Codex CLI**, then choose a host. The setup sheet shows:

- Host: *Asha’s laptop* (online, last seen 12 s ago)
- Installed: codex 0.x.y (meets minimum)
- Account: a…@example.com — **This is the account Codex will use. AVEN never sees its password or token.**
- Working folders: [Add folder] — only these folders are allowed
- Permissions: **Edit files in allowed folders** (on) · **Network access** (off) · **Ask me before running commands outside the sandbox** (fixed on)
- Model: from the CLI’s own catalogue ([`codex models_cache`](../../../deeptutor/services/subagent/models.py))
- Usage: **Counts against your OpenAI account, not AVEN.** Plus an optional AVEN time limit per job

**Connect** stores the host id, adapter version, account fingerprint, folders and permissions.

### 8.5 Delegate a job

From a work item, or by asking Coworker (“have Codex add tests for the parser”), a brief opens with these fields:

- **Task:** add tests for the parser
- **Runs on:** *Asha’s laptop* · Codex · a…@example.com
- **Folder:** `~/code/parser`
- **Allowed:** edit files in this folder; no network
- **Time limit:** 20 minutes
- **Returns:** a summary, changed files with a diff, test output

**Start** binds the job to the work item, host, adapter version, account fingerprint, folder and external session id.

**Progress.** Live events stream from the adapter (Codex JSONL; [`codex.py`](../../../deeptutor/services/subagent/codex.py)). The **Activity** view shows steps, commands and files touched. **Approval** requests from the CLI, where the adapter supports them, appear as exact decisions in Inbox. Otherwise the job runs inside the allowed sandbox only.

**Cancel** sends a stop to the process group. The UI shows **Stopping…** until the exit is confirmed, then **Stopped at 12:14 — 2 files changed before stop**. If the exit cannot be confirmed: **Stop not confirmed — the host is unreachable. We’ll check when it reconnects.**

**Return.** A **changed-files manifest** (path, before/after hash, diff), the final summary and test output, stored as a result attached to the work item. The original files stay on the host. AVEN stores the manifest and the diff, not the repository.

### 8.6 Edge cases

| Case | Shown | Behavior |
|---|---|---|
| Host offline at start | **Waiting for *Asha’s laptop*.** with **Cancel** | Never falls back to another host |
| Host goes offline mid-run | **Lost contact at 12:10 — status unknown.** | On reconnect, reconcile from the host’s record of the original job. No restart without the user’s choice. |
| Resume not supported by the adapter, or the session id is stale | **This session can’t be resumed. Start a new session with the same brief?** | Never resumes silently into a new session |
| Account changed on the host | **Codex on this host is now signed in as b…@example.com, not a…@example.com.** with **Use the new account for future jobs** (a reviewed change) or **Cancel** | Existing jobs stay bound to the old fingerprint |
| Credential expired | **Codex needs you to sign in again on *Asha’s laptop*.** | Sign-in happens on the host, never in AVEN |
| Connection revoked | **Disconnected.** Running jobs are stopped and the stop confirmed | Revocation stops new jobs and in-flight ones |
| Ephemeral session | **This run won’t be resumable.** | Don’t store a session id for `--ephemeral` runs (fixes a current inference in [gap §2.5](agent-capability-gap-analysis.md#25-my-agents-and-external-cli-runtimes)) |

### 8.7 Adapter contract (proposed, extensible)

Each adapter declares a **capability manifest** at a pinned version range:

- `min_version`, `version_probe`
- `auth_status_probe` → `{signed_in, account_fingerprint, plan_hint}`
- `supports`: resume, approval requests, sandbox modes, network toggle, usage events, image input
- `build_command(job)` with an allowlisted flag set (no free `extra_args` for non-admins)
- `parse_event` → typed events (step, tool, file change, approval request, usage, final, error)
- `stop(job)`: process group or API stop, with a confirmation signal
- `collect_outputs(job)` → changed-files manifest

Adapters without a probe or a stop confirmation can be listed, but are marked **Not qualified for delegated work**.

**Gemini CLI status.** Google’s transition notice retired Gemini CLI access for individual, Pro and Ultra accounts on 18 June 2026, while documenting continued access for eligible existing enterprise and paid API-key users under a separate subscription sunset (as cited in the November 21 review; not re-fetched in this pass). Antigravity is the consumer path to investigate. Gemini CLI is qualified separately, and only where a customer has eligible access.

**First qualified path:** Codex CLI on a personal host where AVEN runs as the same person. Reasons: it is the only adapter with confining defaults (`workspace-write`, approval never, network off); it has typed JSONL; it resumes cleanly; it has the most command-build tests ([gap §2.5](agent-capability-gap-analysis.md#25-my-agents-and-external-cli-runtimes)). Claude Code is next, after a permission mode other than `bypassPermissions` is qualified. Antigravity is **investigate**; Gemini CLI is **qualify per eligible customer**.

### 8.8 Acceptance

1. **Pending.** Connect Codex on one host. Start a job. Reopen it from the phone, see live progress, and resume the original session.
2. **Pending.** verified local stop exists. Repeat on the qualified per-user host. Stop the job. The whole process tree exits and the exit is confirmed.
3. **Pending.** Change the CLI account on the host. Resume is blocked with the account message.
4. **Pending.** Take the host offline. The job shows waiting or unknown, and never runs elsewhere.
5. **Pending.** A different AVEN account cannot see or use this connection.

## 9. Permissions by cohort

| Capability | Younger learner | Teen learner | Adult learner | Educator | Institution admin | Professional |
|---|---|---|---|---|---|---|
| Continue on another device | Yes (own items) | Yes | Yes | Yes | Yes | Yes |
| Interactive review offers | If a guardian or admin enables the kind; in-app only | If enabled; can snooze and stop | Opt-in | Opt-in (own learning) | Sets which kinds are available per cohort | Opt-in |
| Background study review (B) | If enabled; assigned or own material only; no web | If enabled | Yes | Yes | Policy | Yes |
| Contextual research (D) | No | If enabled, with no web by default | Yes | Yes | Policy (web, sources) | Yes |
| Exports (E) | View in AVEN; download if allowed | Yes | Yes | Yes | Retention policy | Yes |
| CLI delegation (F) | No | No | If entitled | If entitled | Entitles hosts and accounts | If entitled |
| Out-of-app notifications | No | Guardian decides | Opt-in | Opt-in | Channel policy | Opt-in |
| See another user’s items | — | — | — | Only shared outputs or class-required items, in an assigned class | No content by default; existence and counts for audit | — |
| Guardian (relationship) | Existence, counts, completion; not content | Same | — | — | — | — |

**Design learner and institution variants only after these are decided** (D-13 to D-16):

- **Ages 16–17 and unknown age.** The current learner age bands are 6–8, 9–12 and 13–15 ([`grants.py:24-26`](../../../deeptutor/multi_user/grants.py)). There is no rule for 16–17 or for an account with no recorded age. Until decided, treat both like the teen column with guardian or institution enablement.
- **Who grants permission.** Guardian, institution, or both, and which wins on conflict.
- **Shared results after membership changes.** Who can still view a result shared with a class or group after a member leaves or joins (the §2.5 revoked rule is the proposed default).

Enforcement:

- Learner-route items require an enabled kind in the learning grant ([gap §4.5](agent-capability-gap-analysis.md#45-cohort-and-learner-policy-route)).
- Educator rules require a new enforced role and class workspace. The `teacher` role exists but is not enforced today ([`models.py`](../../../deeptutor/multi_user/models.py)).
- Guardian permissions reuse `view_reports` and `manage_restrictions` ([`guardians.py`](../../../deeptutor/multi_user/guardians.py)).

## 10. Accessibility, language and small screens

- **Viewports:** 360–430 px phones and 768 px tablets in portrait, 1280 px laptops. Nothing scrolls horizontally except tables, inside their own region.
- **Keyboard and screen reader:** every new surface reaches WCAG 2.2 AA. Status changes are announced politely once. Errors are announced assertively and associated with the field.
- **Motion and time:** no time-limited questions. Deadlines on questions show the default action in text.
- **Language:** all strings go through the existing locale files ([`web/locales`](../../../web/locales)). Dates use the user’s locale and time zone. The offer reason uses plain language, and simpler wording for learner accounts.
- **Voice:** recaps and offers can be read aloud with the existing TTS, and the transcript stays visible.

## 11. Measurement

| Area | Measures |
|---|---|
| Continuity | Share of returns that land on the exact target; time from notification or Continue to the target; unknown receipts resolved on another device; stale-confirmation refusals |
| Offers | §5.7 |
| Study reviews and research | Time to ready; checks met per criterion; owner **Mark complete** vs **Ask for changes**; partial and failed rates by reason; executor restarts recovered without repeats; cost per item |
| Exports | Render success rate per format; retries; claim and number parity failures (should be zero); accessibility warnings |
| CLI delegation | Probe failures by type; stops confirmed vs unconfirmed; account-change blocks; jobs lost to host offline |
| Safety | Learner-policy refusals; cross-scope refusals; offers created from unassigned material (should be zero) |

## 12. Decisions that need more evidence

| ID | Status | Decision | Options | Evidence needed |
|---|---|---|---|---|
| **D-1** | ✓ Done — in-app review executor | Run executor placement | (a) In-app executor calling `TurnEngine` under owner leases; (b) a new provider-capable out-of-process worker class | Restart and isolation tests for (a); security review of provider egress for (b). Recommended: (a). |
| **D-2** | Pending — wider migration approval and restore drill | Migration policy for the new responsibility schema level | Fresh new level with old levels read-only, vs an in-place migration | Owner approval; backup and restore drill |
| **D-3** | Pending — cross-device draft decision. Drafts stay local today | Sync unsent drafts across devices | Never; per-draft **Save to this conversation**; automatic | User research on expectations; privacy review for shared devices |
| **D-4** | Pending — wider overlap evidence. Pilot reads both queues and deduplicates proven matches | Which spaced-review scheduler drives offers | Mastery only; Practice only; a merged view | Overlap analysis on real data; learner confusion test |
| **D-5** | Pending | Learner-safe kind route and guardian consent | As proposed in [gap §4.5](agent-capability-gap-analysis.md#45-cohort-and-learner-policy-route), or a stricter variant | Policy and legal review per region; owner approval |
| **D-6** | Pending | Pilot targets for offer usefulness | §5.7 thresholds | Shadow-mode labels from the pilot cohort |
| **D-7** | Pending | Institution override for downloads after withdrawal | Default blocks AVEN-held downloads (§2.5); an institution may allow continued download of licensed material | Institution policy; licensing review |
| **D-8** | Pending | Self-delivery channel | Web Push vs email to self vs both | Delivery-receipt reliability tests; cohort preferences |
| **D-9** | Pending | Execution host agent | Build one, vs only support self-hosted and approved cloud environments | Security review; professional user demand |
| **D-10** | Pending | Antigravity and Gemini CLI | Antigravity: investigate as the consumer path. Gemini CLI: qualify only for customers with eligible enterprise or paid API-key access | A current release check; a qualification run per path |
| **D-11** | Pending | Educator role | Enforce the existing `teacher` role, vs a new class-scoped role | Institution interviews; data access review |
| **D-12** | Pending | Class and exam dates source | Learner-entered; course schedule field; calendar connector | Which source educators maintain reliably |
| **D-13** | Pending | Policy for ages 16–17 and unknown age | Teen rules with enablement; adult rules at 16; block until age is known | Legal review per region; institution input |
| **D-14** | Pending | Who grants learner permissions | Guardian; institution; both with stricter-wins | Policy review; guardian and institution interviews |
| **D-15** | Pending | Visibility of shared results after membership changes | Revoke on leave (default); keep for a grace period; owner decides | Institution policy; privacy review |
| **D-16** | Pending | Run envelope scope beyond the first milestone | One source only; several sources; sources plus web | Evidence from the first milestone’s refusals and user requests |

## 13. First implementation slice

**Goal.** An adult pilot user on a standard (non-learning-policy) account selects messages from **one** AVEN session, accepts a private study review, and receives a verified result. The result survives an executor restart and a lost response, and opens at the same place on another browser through **two entry points**: the status card in the originating conversation and Inbox → **Ready**.

| Area | Included | Excluded |
|---|---|---|
| Scope | Origin (conversation and message ids) and one pinned source on the scope; `study_review_v1` execution policy; enforced run envelope (§4.3a) | Any other kind; more than one source |
| Execution | In-app run executor (D-1a) with owner lease, checkpoints per stage, 3 attempts, usage mapped to accounting | Out-of-process provider workers |
| Result | Canonical result v1 (sections, claims, citations, questions); **Mark complete**, **Accept as partial** and **Ask for changes**; §2.5 rules on the result, card and Inbox | Exports beyond Markdown; editions |
| Return | Conversation status card created from the persisted origin; Inbox → **Ready** item; receipts listed by principal | **Continue** card and resume targets (next step); notifications outside the app |
| Pilot gate | `pilot` mode with a durable profile and a cohort entitlement; learner exclusion unchanged | Learner route; institutions |
| Parallel track | GAP-45 My Agents fix (ships separately); offer shadow evaluator (no UI) for Mastery due reviews | Visible offers (they follow independently of this slice) |

**Exit checks** (all of these must pass):

1. One real review from permitted inputs. **✓ Done** — one live model run with permitted fixture inputs.
2. A lost admission response (saved by AVEN) recovered from the other browser, and a request that never reached AVEN recovered on the originating device only. **Pending** — original replay and receipt lookup are implemented. Record paired packaged cases for saved and never-sent admissions.
3. One executor restart with no repeated stage. **✓ Done** — tested recovery uses committed checkpoints.
4. A withdrawn source, reported. **✓ Done** — source withdrawal and blocked reads covered by named tests.
5. A stale confirmation and a foreign-scope command, both refused. **✓ Done** — stale and foreign-scope cases covered by focused checks.
6. Two-browser open through the conversation card and Inbox, landing on the same result revision. **✓ Done** — exact revision in separately signed-in browser contexts.
9. Access revoked after drafting and before publication: the draft is sealed and never shown. **✓ Done** — the native executor test revokes access during verification and prevents publication.
10. Cancel during a step: **Stopping…** then **Cancelled** only after the stop is confirmed; usage held until then. **Pending** — ledger tests cover the stop condition and held usage. Finish the packaged stop check.
7. Budget and latency recorded. **Pending** — one run records tokens. Cohort budget and latency results are still due.
8. Packaged browser runs on Linux and Windows, plus one physical phone. **✓ Done** — Windows, Linux and Android checks for the private review return.

## 14. Hand-off to visual design

### First Paper pass (the first slice only)

Design one source, one private result and two ways back.

1. **Select messages** in the current conversation (single tab of the source picker: **This conversation**), with the selected range highlighted.
2. **Brief review** (§4.3) with the run boundary stated in plain words: one source, private result, no other tools.
3. **Conversation status card** for every state in §2.2, including **Stopping…**, **Stop not confirmed**, **Outcome unknown**, **Not sent** and the §2.5 withdrawn and revoked variants.
4. **Result view** (§4.5): citations, questions, Checks panel, **Mark complete**, **Accept as partial**, **Ask for changes**, older-version label, withdrawn notice.
5. **Inbox → Ready** item and its withdrawn and revoked variants.
6. **Interactive review offer** that opens the existing Mastery flow (§5.1–§5.4), including the honest-evidence cues (answered unaided vs with help) and **I already know this** as a preference.

### Later passes

- **Continue** card and resume targets (§3.3).
- Full five-tab source picker (§4.2).
- **Needs your input**, **Offers** list and offer history.
- Adaptive session depth controls; teach-back (§5.11).
- Research brief (§6.2), export sheet, render job card, edition coverage (§7).
- My Agents connection and delegated job views (§8).
- Learner, educator and institution variants, after D-13 to D-15.

**States every component must show:** loading; empty; error with recovery; offline or unreachable; access lost (no content); source updated (older-version label); source withdrawn (title only); stale (“changed elsewhere”); unknown outcome; not sent; 360 px layout. Learner variants come after D-13 to D-15.

**Content to finalize with design:** offer wording per cohort, the reason panel copy, consent copy, closure and partial wording, and host and account messages. Add the strings to the locale files during implementation, not before.
