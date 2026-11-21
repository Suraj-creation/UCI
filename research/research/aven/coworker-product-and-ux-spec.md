# Coworker Product and UX Specification — next work

**Status** Planning draft for the visual design pass · **Date** 2026-11-21 · **Inspected checkout** `work` @ `f37c3fd4a74184788caaf6083b1c0565d0221908`.

This document describes the next Coworker experiences in plain language. For each one it gives the entry point, the exact information shown, the user’s choices, the state transitions, error and recovery behavior, permissions, accessibility and acceptance checks. Every claim about current behavior links to the code or test that supports it. Gaps and provider evidence are in the [gap analysis](agent-capability-gap-analysis.md). Build order and architecture are in the [roadmap](recommended-capability-roadmap.md). Current behavior is in the [implemented capabilities](../aven-coworker-implemented-capabilities.md).

**Labels.** **Today** means behavior that exists in the inspected checkout, with its classification (Product, Closed evaluation, Harness only, UI > backend). **Proposed** means behavior this spec asks for. **Decision** points to an open question in [§12](#12-decisions-that-need-more-evidence).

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
| **Ready to review** | run complete, owner closure pending | The result passed automatic checks | **Mark complete**, **Ask for changes** |
| **Partly done** | `partially_completed` | Some criteria met; the gaps are listed | Accept as partial, ask for changes, reopen |
| **Completed** | `completed` | The owner marked it complete | Reopen, export, revise |
| **Couldn’t finish** | `failed` | Attempts exhausted; the reason is shown | Retry (new run), revise, cancel |
| **Cancelled** | `cancelled` | Stopped by the owner; in-flight steps are listed | Reopen through revision |
| **Outcome unknown** | receipt `unknown` | A command may have applied; the original is being checked | **Check saved result** |

Transitions into **Working**, **Ready to review**, **Partly done** and **Couldn’t finish** are server-only. Only owner commands cause **Completed**, **Paused**, **Cancelled** and revisions. Pause and cancel fence the active run before they are confirmed. The UI shows **Stopping…** until the fence is confirmed.

### 2.3 Offer states

`proposed → shown → (accepted | snoozed | dismissed | expired | suppressed)`. A snoozed offer returns as `shown` at its new time, if it is still eligible. **Stop offers like this** sets the kind’s opt-in to off and dismisses every open offer of that kind. `suppressed` records why an eligible signal produced no visible offer: quiet hours, daily cap, duplicate, stale source, opt-in off, or access lost. Only accepting creates work.

### 2.4 Wording rules

- Name the source with its human label and its date: “From your Mastery review of *Photosynthesis — light reactions*, due today.”
- Say **Saved** only when a receipt confirms it. Say **We couldn’t confirm this was saved** when the receipt is unknown.
- Never say “done” for a run that finished without the owner’s closure. Say **Ready to review**.
- Say what a control does: **Snooze until tomorrow 4 pm**, **Stop review offers for this course**.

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

A resume target is created or updated by the server when one of these happens: a work item is accepted, a run changes user-visible state, a decision or question opens, a result revision is created, or the user explicitly selects **Keep my place**. It contains:

- account, workspace, kind (`conversation | work_item | decision | question | result | offer`), object id, revision;
- an optional message anchor, an optional view (`overview | activity | outputs | result:<section-id>`) and an `updated_at`;
- **no message text and no draft text.**

The **Continue** card shows up to three targets: title, state chip, source label, “updated 12:31 on another device” when it changed elsewhere, and one primary action (**Open**, **Answer**, **Review**). Opening a target revalidates access. If revalidation fails, the card explains why (§3.4) and offers the recovery.

### 3.4 Edge cases

| Case | What the user sees | Behavior | Reuse |
|---|---|---|---|
| **Unsent draft on the laptop** | On the phone: nothing, by design. On the laptop: the draft is still there. | Drafts are device-local. | [`workspace-drafts.ts`](../../../web/lib/workspace-drafts.ts) |
| **A send whose acceptance is uncertain** | Laptop: **We couldn’t confirm this was sent.** Phone (same account): the Continue card shows **1 message to check in *Cell biology — week 6***. | The server lists the principal’s unresolved submission ids. Opening the conversation shows the message if admitted. If not admitted, the phone says **Not received — resend from the device where you wrote it**. The phone cannot see the text. | `client_submission_id` reservation ([`service.py:205-221`](../../../deeptutor/app/service.py)) |
| **An acceptance whose receipt is unknown** | Both devices: **Outcome unknown — Check saved result.** | Receipt lookup by the original id works from any device (new listing by principal). A replacement acceptance is held until the original resolves. | [`ledger.py:1418-1457`](../../../deeptutor/services/responsibility/ledger.py) |
| **Two devices edit the same work item** | The second device: **This changed on another device. Load latest version — your edits are kept.** | `expected_scope_version` conflict, unchanged | [`lifecycle.py:193-200`](../../../deeptutor/services/responsibility/lifecycle.py) |
| **Two devices send in one conversation** | The second device: **Another device is replying here. Your message is kept — send when it finishes.** | Retryable `busy`; the text stays retained. Proposed: the idle tab subscribes to the session so it sees the other turn live. | [`unified_ws.py:296-313`](../../../deeptutor/api/routers/unified_ws.py) |
| **Two devices answer one question** | The second answer: **Already answered on another device: “Chapter 3 only”.** | First answer wins; idempotent consumption | Parked `ask_user` pattern |
| **Two devices edit one result** | **Revision 4 was saved on another device. Compare, or keep yours as revision 5.** | Revision token on the result; no silent overwrite | Unlike Co-writer today ([`co_writer.py:846`](../../../deeptutor/api/routers/co_writer.py)) |
| **Expired access** | **Your session ended. Sign in to continue to *Light reactions review*.** | Login keeps `next` (the resume target link). In-memory text is lost, so drafts must be in IndexedDB before redirecting. Responsibility proofs bind the token, so old confirmations are refused after sign-in. | [`client.ts:38-46`](../../../web/shared/api/client.ts), [`container.py:77-113`](../../../deeptutor/app/container.py) |
| **Access revoked or workspace removed** | **You no longer have access to this item.** No title or content is shown. | Hidden on every device at the next request | Existing access-lost handling |
| **The source changed after acceptance** | **The lesson was updated after this review was prepared (yours used revision 3; current is 4). Prepare a new review / Keep this one.** | Pinned source revision; a new review is a revision of the work item | Reading revisions ([`reading/store.py`](../../../deeptutor/reading/store.py)) |
| **The source was withdrawn** | **The source is no longer available. The review stays, marked as based on a withdrawn source.** Exports follow the withdrawal policy (§7.6). | Access check per open | U2 withdrawal pattern |
| **Execution host offline** | **Waiting for *Asha’s laptop* to come online. Nothing has run since 12:02.** | No fallback to another host or account (§8) | Proposed |
| **The backend itself runs on the laptop** | On the phone: **AVEN on *Asha’s laptop* isn’t reachable.** | A self-hosted backend that sleeps cannot serve the phone. Turns lose their lease and are reclaimed as failed ([`service.py:604-660`](../../../deeptutor/app/service.py)). Recommend a hosted deployment for continuity. | Device handoff link (no `next` today) |

### 3.5 Permissions

Resume targets are private to the account and workspace. Guardians and educators never see another user’s resume targets. A device-PIN learner session sees only learner-route items (§9).

### 3.6 Accessibility

- The Continue card is a list with one heading and one primary action per item.
- The banner “updated on another device” is announced politely (`aria-live="polite"`) once, not on every poll.
- Focus moves to the anchored message or section after opening a target.

### 3.7 Acceptance

1. Accept on the laptop, close it, restart the run executor once, and open the phone. The phone shows the same result revision, through all four entry points.
2. Lose the acceptance response on the laptop. The phone resolves it with **Check saved result** to the same work item. No duplicate is created.
3. Open the conversation on two browsers and start a turn on one. The other shows it live, and its own send is held, not lost.
4. Expire the token during the phone visit. After sign-in, the user lands on the same item, and an old confirmation is refused.
5. Revoke workspace access. Both devices hide the item on the next request.
6. Test at 360 × 640 and 1280 × 800 web viewports, then on a physical phone (still outstanding in the current evidence).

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

### 4.4 Progress

In the conversation a status line updates in place: **Queued → Reading your source → Writing recap → Checking against your source → Ready to review**. The work item’s **Activity** shows each checkpoint with a time. **Add a note** (for example “focus on ATP synthase”) is recorded and applied at the next stage, with a history entry.

### 4.5 Result and closure

The result view shows:

- the recap with inline citation markers that open the exact message or reading location;
- questions with a **Show answer** reveal;
- a **Checks** panel listing each criterion as **Met**, **Not met** or **Couldn’t check**, with a reason;
- the source revision and the time it was read.

Owner choices: **Mark complete**, **Ask for changes** (which creates a revision and a new run), **Export** (§7), **Practice these questions** (opens the adaptive session, §5.3).

### 4.6 Errors and recovery

| Failure | Shown | Recovery |
|---|---|---|
| Source no longer readable at claim time | **Blocked — the selected lesson is no longer available to you.** | Pick another source (revision) or cancel |
| Run interrupted | **Working — resumed after an interruption at 9:14** (Activity shows both attempts) | Automatic from the last verified checkpoint |
| Attempts exhausted | **Couldn’t finish — the model service didn’t respond after 3 tries.** | **Try again** (new run, same revision) |
| A check fails | **Partly done — 2 of 3 criteria met.** The unmet criterion is named. | Accept as partial, ask for changes |
| Budget reached | **Paused — this review reached its usage limit.** | Raise the limit (if allowed) or cancel |
| Admission response lost | **Outcome unknown — Check saved result** | Receipt lookup, from any device |

### 4.7 Acceptance

These follow the [roadmap exit evidence](recommended-capability-roadmap.md#milestone-1--a-private-study-review-that-finishes-and-follows-you):

- One real review is prepared from permitted inputs.
- A lost admission response is recovered.
- One executor restart repeats no completed stage.
- A blocked or withdrawn source is reported openly.
- A second browser opens the result.
- A stale or foreign-scope command is refused.
- Budget and latency are reported for the named cohort.

## 5. Experience C — Proactive, adaptive learning help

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

The interactive choices run as ordinary chat turns under the learner’s normal policy. They need no background work item. This is why the first offers can ship before background execution (see the [roadmap](recommended-capability-roadmap.md#recommended-order-and-why-it-changed)). **Prepare a review for later** is a third option once Experience B exists. It opens the Experience B brief prefilled with the offer’s source.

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
5. **Record evidence.** Answers are graded and recorded as normal Mastery evidence. The offer itself never writes grades.

### 5.4 Correcting a wrong inference

**That’s not right** offers:

| Option | Effect |
|---|---|
| **I already know this** | Records a learner override request. A learner override is applied through the existing objective override endpoint only if the learner confirms. Future offers for this objective are suppressed for 14 days. ([`mastery_path.py:691`](../../../deeptutor/api/routers/mastery_path.py)) |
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

### 5.7 Measuring usefulness

| Measure | Definition | Target for the pilot (decision D-6) |
|---|---|---|
| **Acceptance rate** | Offers accepted ÷ offers shown | Report; no target before shadow data |
| **Meaningful completion** | Accepted offers where the learner answered at least 2 questions or read the recap to the end | ≥ 50% of accepted |
| **Learning effect** | Retention on the next scheduled review for offered vs. unoffered due objectives (randomized holdout) | Positive and significant at pilot scale |
| **Interruption cost** | Dismissals, **Stop offers like this**, and “not at this time” corrections ÷ shown | ≤ 20% dismissed; stop rate tracked weekly |
| **False interruption** | Shown offers the learner labeled wrong topic or already known | ≤ 10% |
| **Missed opportunity** | Due objectives with no offer and no self-started review within 48 h (sampled) | Report |
| **Study completion** | Due reviews completed within 24 h of the due time, before and after opt-in | Increase |
| **Time to return** | Time from offer shown to the learner opening it | Report |
| **Suppression mix** | Counts by reason (quiet, cap, duplicate, stale, opt-in off, access lost) | Report; no unexplained suppressions |

The pilot runs in **shadow mode** first: offers are computed and stored but not shown. Label a sample for relevance and timing, then compare with what learners actually did. Show offers only after shadow precision meets the target.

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

1. Replaying the same Mastery due signal produces one offer.
2. Snooze and dismiss create zero practice results, zero work items and zero messages.
3. A quiet-hours or cap suppression is recorded with its reason and visible in offer history.
4. A correction changes later offers. The original evidence row stays in history, with a void flag only if the learner voided it.
5. A guardian disabling the kind stops evaluation for that learner and hides open offers on both devices at the next request.
6. A learner account cannot get an offer from unassigned material.

## 6. Experience D — Research a concern from an earlier conversation

### 6.1 Journey

1. **Phone, 1:20 pm.** The user tells Coworker: “We discussed this topic this morning. I was worried about X because of the work I’m doing. Research it and let me know.”
2. **Coworker identifies the context.** It searches this workspace’s conversations from today and proposes: **Is this the conversation?** *Grant proposal — methods, 9:40–10:15* (3 matches for “X”). The user can pick another thread, add notes or a notebook record, or add learning material. The picker is the §4.2 source picker.
3. **Coworker drafts the brief** (§6.2). The user edits it and selects **Start research**.
4. **The work continues** while the phone is locked. It asks for input only when a rule in the brief requires it (§6.4).
5. **Laptop, 4:00 pm.** Inbox → Ready: *Research: sample-size risk for X — Partly done (2 of 3 questions answered)*. The user opens the result, reviews the claims and conflicts, and selects **Back to the conversation**. The original thread opens at the 9:52 message, with a link card for the result.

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
- **Return.** The originating conversation gets a compact card: **Research ready — Partly done · open result**. The card is created from the persisted origin, not from client memory.

### 6.6 Errors

| Failure | Shown | Recovery |
|---|---|---|
| The selected conversation was deleted after acceptance | **Blocked — the source conversation is no longer available.** | Continue without it (revision) or cancel |
| Web search disabled by policy mid-run | **Paused — web search is no longer allowed for this account.** | Continue with the remaining sources (revision) or cancel |
| All sources unreachable | **Couldn’t finish — none of the allowed sources could be read.** with a list | Retry later, add sources |
| A finished result has no supported claims | **Couldn’t finish — no supported answer was found.** (never shown as a success) | Revise the question |

### 6.7 Acceptance

1. The brief includes only the selected passages, and the result cites them by message id.
2. A simulated unreadable source appears under **Couldn’t check**.
3. A restart resumes without repeating completed blocks, and the citation ids are stable.
4. Two conflicting sources are shown as a conflict, not merged.
5. **Back to the conversation** works after a reload and on another browser.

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
- **When a source is withdrawn** or access to it is revoked, results that cite it show a banner: **One source was withdrawn on 21 Nov.** The policy (Decision D-7) chooses between:
  - (a) keeping exports downloadable, with a notice;
  - (b) blocking new downloads of exports that embed withdrawn content, while still listing them.

  The U2 withdrawal pattern implements (b) for artifacts today.

### 7.7 Accessibility

- PDFs are tagged, with a reading order, headings, alt text and table headers. Language metadata is set.
- DOCX uses real heading styles and table header rows.
- Slides have titles, reading order and speaker notes carrying the omitted detail.
- An automated check runs per render (heading structure, alt text present, contrast for templates) and reports **Accessibility checks: 2 warnings** with details.

### 7.8 Acceptance

1. Edit once. Export PDF and DOCX from that revision. Every claim id, number and citation appears in both, and the metadata names the revision.
2. Create a PPTX edition. Its coverage list matches what the deck contains.
3. Fail a render, then retry. The research run count is unchanged.
4. Withdraw a source. Older exports follow the chosen policy on every route (Outputs, Inbox, conversation card).
5. Preview on a 360 px viewport with no horizontal page scroll.

## 8. Experience F — Delegate to a CLI the person already uses

### 8.1 Precondition

GAP-45 must be fixed first. Today, local CLIs run with the AVEN server OS user’s environment and logins. Their default permission modes are autonomous. Any non-learner account can create a connection ([gap §2.5](agent-capability-gap-analysis.md#25-my-agents-and-external-cli-runtimes)). The experience below assumes:

- connection creation requires an entitlement for the account and the host;
- each run is bounded by a timeout and a process-group stop.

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

**First qualified path:** Codex CLI on a personal host where AVEN runs as the same person. Reasons: it is the only adapter with confining defaults (`workspace-write`, approval never, network off); it has typed JSONL; it resumes cleanly; it has the most command-build tests ([gap §2.5](agent-capability-gap-analysis.md#25-my-agents-and-external-cli-runtimes)). Claude Code is next, after a permission mode other than `bypassPermissions` is qualified. Antigravity and Gemini CLI are **investigate**.

### 8.8 Acceptance

1. Connect Codex on one host. Start a job. Reopen it from the phone, see live progress, and resume the original session.
2. Stop the job. The whole process tree exits and the exit is confirmed.
3. Change the CLI account on the host. Resume is blocked with the account message.
4. Take the host offline. The job shows waiting or unknown, and never runs elsewhere.
5. A different AVEN account cannot see or use this connection.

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

| ID | Decision | Options | Evidence needed |
|---|---|---|---|
| **D-1** | Run executor placement | (a) In-app executor calling `TurnEngine` under owner leases; (b) a new provider-capable out-of-process worker class | Restart and isolation tests for (a); security review of provider egress for (b). Recommended: (a). |
| **D-2** | Migration policy for the new responsibility schema level | Fresh new level with old levels read-only, vs an in-place migration | Owner approval; backup and restore drill |
| **D-3** | Sync unsent drafts across devices | Never; per-draft **Save to this conversation**; automatic | User research on expectations; privacy review for shared devices |
| **D-4** | Which spaced-review scheduler drives offers | Mastery only; Practice only; a merged view | Overlap analysis on real data; learner confusion test |
| **D-5** | Learner-safe kind route and guardian consent | As proposed in [gap §4.5](agent-capability-gap-analysis.md#45-cohort-and-learner-policy-route), or a stricter variant | Policy and legal review per region; owner approval |
| **D-6** | Pilot targets for offer usefulness | §5.7 thresholds | Shadow-mode labels from the pilot cohort |
| **D-7** | Export behavior after source withdrawal | Keep downloadable with a notice, vs block downloads | Institution policy; licensing review |
| **D-8** | Self-delivery channel | Web Push vs email to self vs both | Delivery-receipt reliability tests; cohort preferences |
| **D-9** | Execution host agent | Build one, vs only support self-hosted and approved cloud environments | Security review; professional user demand |
| **D-10** | Gemini CLI and Antigravity | Investigate the current upstream status and stability | A current release check; a qualification run |
| **D-11** | Educator role | Enforce the existing `teacher` role, vs a new class-scoped role | Institution interviews; data access review |
| **D-12** | Class and exam dates source | Learner-entered; course schedule field; calendar connector | Which source educators maintain reliably |

## 13. First implementation slice

**Goal.** An adult pilot user on a standard (non-learning-policy) account selects one AVEN session, accepts a private study review, and receives a verified result. The result survives an executor restart and a lost response, and opens on another browser through **Continue** and Inbox.

| Area | Included | Excluded |
|---|---|---|
| Scope | Origin (conversation and message ids) and pinned source on the scope; `study_review_v1` execution policy | Any other kind |
| Execution | In-app run executor (D-1a) with owner lease, checkpoints per stage, 3 attempts, usage mapped to accounting | Out-of-process provider workers |
| Result | Canonical result v1 (sections, claims, citations, questions); **Mark complete** and **Ask for changes** | Exports beyond Markdown; editions |
| Return | Resume targets; **Continue** card in Chat home; Inbox → **Ready** item; conversation status card; receipts listed by principal | Notifications outside the app |
| Pilot gate | `pilot` mode with a durable profile and a cohort entitlement; learner exclusion unchanged | Learner route; institutions |
| Parallel track | GAP-45 My Agents fix; offer shadow evaluator (no UI) for Mastery due reviews | Visible offers |

**Exit checks** (all of these must pass):

1. One real review from permitted inputs.
2. A lost admission response, recovered from the other browser.
3. One executor restart with no repeated stage.
4. A withdrawn source, reported.
5. A stale confirmation and a foreign-scope command, both refused.
6. Two-browser open through Continue and Inbox.
7. Budget and latency recorded.
8. Packaged browser runs on Linux and Windows, plus one physical phone.

## 14. Hand-off to visual design

**Screens and components to design**, in priority order:

1. **Continue card** (Chat home and Coworker): item, state chip, source, “changed on another device”, primary action, empty state.
2. **Source picker** (§4.2): tabs, multi-select messages, learner-restricted variant.
3. **Brief review** for study review and research (§4.3, §6.2): editable fields, included and excluded context, **Ask me before** rules.
4. **Work item status** in the conversation and in **Activity**: the states in §2.2, including **Stopping…** and **Outcome unknown**.
5. **Result view** (§4.5, §7.1): citations, questions, the Checks panel, Versions, owner closure.
6. **Inbox** additions: **Ready**, **Needs your input**, **Offers**.
7. **Offer card** and the **Why am I seeing this?** disclosure (§5.1–§5.2), plus the correction sheet (§5.4) and offer settings and history.
8. **Adaptive review session** controls: Shorter, Go deeper, Example, Explain differently, Read it to me, Draw it.
9. **Export sheet**, render job card, edition coverage panel (§7.2–§7.3).
10. **My Agents connection setup** showing the three facts, host status, the delegated job view with stop confirmation, and the changed-files manifest (§8).

**States every component must show:** loading; empty; error with recovery; offline or unreachable; access lost (no content); stale (“changed elsewhere”); unknown outcome; learner variant; 360 px layout.

**Content to finalize with design:** offer wording per cohort, the reason panel copy, consent copy, closure and partial wording, and host and account messages. Add the strings to the locale files during implementation, not before.
