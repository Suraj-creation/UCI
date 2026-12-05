# Coworker and Personal Agent: hands-on verification of the 2026-11-24 product audit

**Date:** 2026-11-24. **Code under test:** `work` tip `da3d6364c5227ff52d339f5c86944dcc0452d319`, merged into branch `claude/inspiring-edison-8lid5d` (merge commit `eee6983`). **Method:** the platform was installed and run on Linux (CPython 3.13.18, SQLite 3.53.1, Node 22.23.5), driven through a real Chromium browser (Playwright, desktop 1280 px and phone 390 px), and cross-checked against source and tests by two read-only reviewers. Every claim below carries one of these verdicts.

| Verdict | Meaning |
| --- | --- |
| **CONFIRMED (live)** | Observed in the running product, in the browser or over HTTP. |
| **CONFIRMED (code)** | Source and tests back it; not exercised live here (reason given). |
| **PARTIAL** | True with a material qualification. |
| **CORRECTION** | The audit text is wrong or misleading as written. |
| **NOT VERIFIED** | Could not be established in this run. |

The pasted audit stopped part-way through section 3 (Reviewed memory). Sections 4–10 (learning pilots, EGM decisions, full checklist, evidence) were not provided, so only the claims about them in the opening summary are covered (section 6).

## 1. Bottom line

**Is the audit's central claim correct? Yes, and it is unusually candid.** Coworker is the ordinary Chat in a floating panel. A responsibility is a saved, tracked outcome. An ordinary accepted responsibility sits at **Waiting for execution support** and nothing executes it. The Work tools are controlled synthetic exercises. All of that was reproduced live. The Personal Agent promise (hand over an outcome, leave, come back to verified work) is **not delivered**, and the audit says so correctly.

**What needs fixing in the audit text (section 4):**

1. The launcher is not an "AVEN Chat icon". It is a blue disc with the letter **C** and the word **Coworker**.
2. "No saved … scheduled assignment … from that send" is too strong. Ordinary Chat carries a model-callable `cron` tool. A Coworker send persisted a real scheduled job when the model called it (proven live).
3. Accounting numbers and labels are **per store level**. The "4 attempts" and the five-label set apply only at levels 3–4. At the U2 level the page shows 8 tries and a different label set.
4. Synthetic occurrences and governed memory **cannot be turned on in the real backend at all**. The product container never supplies the test clock. Putting those operator files in place made the whole Responsibilities feature unavailable (`occurrence_clock_unavailable`).
5. Prerequisites the audit omits: a non-admin account with no administrator-assigned model gets **"Feature locked"** on Chat, so Coworker does not appear.
6. Inbox has three filters; "Ready" is "Results" renamed, and "Offers" is a conditional link.

**What needs improving in the product (section 5):** there is no bridge from an accepted outcome to any work on that outcome. The U2 and planning exercises ignore what the user asked for. Enablement is fixture-grade (hand-written 0600 files, workers started by hand, store level fixed at creation, 2-hour window). The study-review pilot did not reach a ready result in this Linux run.

## 2. What was run

| Env | What | Ports | Model | Purpose |
| --- | --- | --- | --- | --- |
| **A** | Real server (`python -m deeptutor.api.run_server`) plus Next dev, default settings, local single-user mode | 8101 / 3801 | Stub | What a default install shows |
| **C** | Real server, native login, evaluation marker, operator files up to **U2 level** (handoff, accounting, effects, U2), four U2 workers, one planner, one effect preparer, started by hand | 8102 / 3802 | Stub | Coworker plus Responsibilities end to end in the real product |
| **D** | Repo evaluation fixture (`tests/responsibility/evaluation_app.py serve --n7`), full chain incl. **occurrences and memory** | 8103 / 3803 | none (no chat) | The only place those two tools can run |
| **E** | Repo fixture, companion mode, study-review pilot | 8104 / 3804 | Canned fixture | Study review and Inbox "Ready" |

**Stand-ins to keep in mind.** The language model in A and C is a deterministic stub that echoes the last user message (it is not a model). Everything after the model (turn engine, tools, storage, UI, responsibility ledger, workers, fake receiver) is the real code. Envs D and E run the repo's own test fixture app, not the product server. Accounts are synthetic users created by the repo's bootstrap. No real provider, mailbox, microphone or speaker was used.

**Automated suites run on this Linux host:**

| Suite | Result |
| --- | --- |
| Web (vitest): `tests/companion*`, `responsibilit*`, `study-review*`, `learning-offer*`, `sidebar-defaults` | **22 files, 741 tests, all passed** |
| Backend (pytest): `tests/responsibility` with `--require-qualified-storage` | **1074 passed, 17 skipped, 3 failed** (10 min 43 s). The skip reasons were not collected. |

The three pytest failures are stale tests, not feature breakage: `test_openapi_existing_paths_and_components_unchanged` pins 571 paths / 398 components but the API now has 588 / 426; and two `test_handoff_listener` cases use a test double without `learning_offers`, which the application lifespan now reads. The pinned-count test is an actual contract guard that has fallen behind the feature set.

## 3. Claim ledger

### 3.1 Floating Coworker

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 1.1 | Coworker and main Chat use one conversation. A send from a blank Chat saves it and opens its Chat page; the reply appears in both. | **CONFIRMED (live)** | A: Coworker send moved to `/chat/unified_<id>`; the main page showed the same user message and reply. The stub's request log shows one ordinary agent turn with **26 tools** mounted. Code: `CompanionConversation.tsx:518` calls the shared `invokeSendMessage` (`ChatStateAdapter.tsx:4165`). |
| 1.2 | Opening checks account, workspace, Chat access and model availability. | **CONFIRMED (live)** | A: panel reads "Ready · stub-model". C: before a model was granted, Chat showed **"Feature locked: Your account doesn't have an LLM model assigned yet"** and no launcher rendered. See correction C5. |
| 1.3 | A reading page or file behind the panel is not passed. | **CONFIRMED (live)** | The panel on `/settings` says "This page's content will not be attached." Send carries only the draft text and model choice (code). |
| 1.4 | On Settings and utility pages the panel offers "Open conversation". | **CONFIRMED (live)** | A `/settings`: launcher, panel text above, click leads to `/chat`. |
| 1.5 | Type, choose a **Conversation model**, **Send**; one message and one reply are saved. | **CONFIRMED (live)** | Seen on A and C. Extras the audit does not mention: **Keep my place**, **View tracked responsibilities**, and the panel shows the reply but not the user message. |
| 1.6 | **Cancel response** stops the exact reply; requested, confirmed and unconfirmed are distinct. | **CONFIRMED (code)** | `CompanionConversation.tsx:568-595`, `ChatStateAdapter.tsx:4250-4276`, `companion-conversation.spec.tsx:1106-1150` (passed). Not live: the stub replies instantly. The UI says "acknowledged", not "confirmed". |
| 1.7 | Closing keeps an unsent draft for the same conversation and workspace. | **PARTIAL** | Draft is React state (survives minimise; account, workspace or chat change retires it; uncertain write directs the user to the conversation; tests pass). Code reading: `CompanionHost.tsx:506-512` keys the host by pathname, so **a route change remounts and drops the draft** except the new-chat handoff. No test covers that. |
| 1.8 | Voice: record, discard, finish and transcribe, edit, send; play aloud; stop audio. No live calls. | **CONFIRMED (code)** / **NOT VERIFIED (live)** | Strings and logic present; 60 s recording cap tested. With no speech service configured the panel states "Recording is unavailable for this account" and "Speech playback is unavailable for this account". No microphone or speech provider here. |
| 1.9 | Keyboard operable; narrow-screen adaptation. | **CONFIRMED (live)** | 390×844 emulation: launcher 123×44 px, dialog 358 px wide inside a 16 px gutter, no horizontal scroll, focus moves into the dialog, **Escape closes it and focus returns to the launcher**. Emulation, not a physical phone (as the audit says). |
| 1.10 | The launcher is "an icon for AVEN Chat"; no persona, counter or wake word. | **CORRECTION** | It is `PartnerAvatar`: a blue disc with the initial **C** and the visible text **Coworker** (`CompanionHost.tsx:372-377`). No persona, counter or wake word exists (confirmed). |
| 1.11 | If the panel code fails to load, the regular conversation is offered. | **CONFIRMED (code)** | `lazy.tsx:26-33`; `companion-access.spec.tsx` cases passed. |
| 1.12 | **Interactive** (beside Quiet and Step by step) is a Chat teaching mode, separate from Coworker. | **CONFIRMED (live)** | Chat shows "Learning mode: Chat / Step by step / Quiet / Interactive. Listen, then enable your microphone to ask questions aloud." |
| 1.13 | "Compare three Python courses and bring me a plan tomorrow" creates **no saved responsibility, grant, scheduled assignment or tomorrow delivery**. | **PARTIAL / CORRECTION** | Responsibility: none created (A: availability `off`, Task Board empty; C: list still empty after sending). Grant: no path found. **Schedule: contradicted.** See section 3.5. |

### 3.2 From chat to a saved outcome

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 2.1 | **Draft a responsibility** and **Use this reply as a starting point** appear in an eligible ordinary chat. | **CONFIRMED (live)** | C, after a send: panel buttons `Close coworker | Keep my place | Send | Draft a responsibility | Use this reply as a starting point | View tracked responsibilities`. On default install A none of the three responsibility controls render (`mode: off`). |
| 2.2 | Review form names workspace and owner, names the source conversation, auto-fills nothing, copied reply is an expandable reference. | **CONFIRMED (live)** | C form: "Workspace Tracking / Owner account alice / From the conversation "…" / Selected reply / Title / Outcome / Completion criteria / Criterion 1 / Add criterion / Tracking access window". Title and Outcome started empty. |
| 2.3 | Limits: title 160, outcome 4000, criterion 1000, 1–20 criteria. | **CONFIRMED (code)** | `web/features/responsibilities/model.ts:119-127`; backend `config.py` required limits match. |
| 2.4 | "Tracking only" notice; **Accept and track**; "Tracking accepted"; state starts at **Waiting for execution support**; **Return to conversation**. | **CONFIRMED (live)** | C: "Tracking accepted / Record version 2 · Scope version 1 / Return to conversation / Waiting for execution support: Your responsibility and planning intent are saved. Execution support is unavailable, so work has not started." Return link only for a saved source chat (code). |
| 2.5 | Example "Find a Python course I can finish in two weeks": it will still say waiting; **Start U2 study** runs the same fixed study and leaves the course request as tracked text. | **CONFIRMED (live)** | Exactly this scope was accepted. The U2 report and all four artifacts contain no occurrence of "course" or "two weeks" (section 3.4). |

### 3.3 Responsibilities tab

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 3.1 | Accepted records are tracked only; no general executor. | **CONFIRMED (live)** | Availability JSON: `"tracking_supported":true,"execution_supported":false`. Code: `models.py:195-201` rejects anything but false; `execution_policy` is the literal `tracking_only`; `test_lifecycle.py:224` asserts execute/complete/set_running commands are unrepresentable. |
| 3.2 | Overview: **Revise scope** (new version), **Pause tracking**, **Resume tracking**, **Cancel responsibility**, each with confirmation. | **CONFIRMED (live)** | C probe record: pause dialog "Pause this responsibility? … Record version 2 · Scope version 1" then version 3, state **Paused**; resume and cancel dialogs likewise; cancel ended in **Cancelled** with only **Revise scope** offered. |
| 3.3 | A paused record stays paused when revised unless explicitly resumed. | **CONFIRMED (live)** | Revise while paused gave Record 4 · Scope 2, still **Paused**; the form has an opt-in "Resume after this scope revision" checkbox. |
| 3.4 | Reopening a cancelled record needs an explicit reviewed revision; resume returns to waiting. | **CONFIRMED (code)** | `lifecycle.py:213, 232-233`; `test_lifecycle.py:259-271`. Cancelled state offered Revise scope live; reopen itself not exercised. |
| 3.5 | Activity shows history and **Open original receipt**; Outputs shows U2 files; **Work tools** exists. | **CONFIRMED (live)** | All present. Nuance: the default (no `view`) page renders Overview, the Work tools sections and History together. Receipt contents not opened live. |
| 3.6 | Inbox: **Decisions** (Review action), **Results** (Acknowledge notice, Acknowledged results), **Needs reconciliation** (Check original outcome), **Ready**, **Offers**. | **PARTIAL** | D live: Decisions "No decisions awaiting review"; Results lists "Daily study reminder · Report available · View result"; Needs reconciliation "No unresolved operations or saved receipts". There are **three** filters. **Ready** is **Results relabelled** when a study-review pilot exists (E live: "Decisions / Ready / Needs reconciliation"). **Offers** is a conditional link; without the pilot the page says "Study suggestions are unavailable." |
| 3.7 | Stale actions fail safely (version guard). | **CONFIRMED (live)** | API: `cancel` and `pause` sent with old versions returned `outcome: rejected, reason: version_conflict`, record unchanged (`waiting`, version 2). |
| 3.8 | Two browser contexts: one sees the other's pause. | **CONFIRMED (live)** | A second tab showed "Record version 4 · Scope 2" before any reload. Consequence: the UI usually syncs before a stale click can occur, so the visible stale-cancel path is mostly pre-empted; the guard is in the backend. |
| 3.9 | Account and workspace isolation. | **CONFIRMED (live)** | bob requesting alice's record and workspace snapshot: HTTP **403 `access_denied`**. |
| 3.10 | Off by default; needs a time-limited evaluation on qualified local storage; separate access checks per feature; administrator label alone does not enrol an account. | **CONFIRMED (live)** | A: `{"mode":"off","enabled":false,"available":false,"reason":"disabled","execution_supported":false}`, `/responsibilities` shows "Responsibility tracking unavailable"; the sidebar has no Responsibilities entry. C: `mode: evaluation, available: true` with `evaluation_expires_at` two hours out and `inspection_until` 30 minutes later. Enrolment by `synthetic_uids` (code). **Extra prerequisites found, see C5 and C4.** |

### 3.4 Work tools

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 4.1 | **Sample planning handoff:** a separate planner claims the unit, writes progress, proposes two research tracks plus synthesis plus challenge; the plan is not adopted; no control to adopt or run it. | **CONFIRMED (live)** | C: within about a second of acceptance the separately started worker `w_alpha` claimed it ("Fence version 1 … Attempts (1 of 3): Succeeded … 4 checkpoints, 3138 checkpoint bytes … Proposal recorded, not adopted"); four tracks listed; the section has **no button** (page buttons listed). Code: 3 progress checkpoints then the proposal (the UI's "4" counts the proposal). Two further points: the track text is a **template that interpolates the responsibility title** ("Survey candidate resources for: Find a Python course…"); worker restart and resume were **not** exercised live (code and tests only). |
| 4.2 | **Accounting:** parent 4 attempts, 1,048,576 bytes, 40 units (8 recovery); attempt 278,528 bytes and 16 units; money unavailable. | **PARTIAL** | C at U2 level, live: **Tries allowance 8**, bytes 1,048,576, test units 40 with 8 protected; action review "Maximum 278,528 bytes / 16 units"; "Pricing is unavailable for this local test." The 4-attempt parent limit holds only at levels 3–4 (U2 raises it to 8, occurrences to 24: `u2_config.py:12`, `occurrence_config.py:10`). Payer ceilings are not shown in the UI. |
| 4.3 | The five labels Used / In use now / Uncertain / Set aside for recovery / Remaining for new work. | **CORRECTION** | Those labels are the level-3 view (`AccountingSection.tsx:62-67`). At level 4 and above the page uses **Allowance / Used / Held for current work / Uncertain / Unspent and unheld recovery protection / Remaining within allowance / Above the limit** (seen live). |
| 4.4 | **Exact test message / test document:** exact text, target, audience, deadline; **Approve and run test action** permits that operation once; **Reject exact action**; attachments refused; **Stop new test actions**, **Stop outcome checks**; one receiver call equals one test unit; chat cannot approve. | **CONFIRMED (live)** | C full run with a separately started preparer (`w_beta`): form (permission name, target, subject, body, consent checkbox) then "Ready for exact review" showing digest, account, workspace, target `test-recipient`, audience, **Attachments: None**, and body `<b>markup stays inert</b>` rendered as literal text. Approve: "Original operation admitted … confirmed successful by the test receiver … Final usage recorded … definitive stop recorded … Possible invocations 1 · Recorded receiver invocations 1 · Committed test effects 1"; usage **1 unit, 4,033 bytes**. The review expired five minutes after preparation (6:09 → 6:14 PM). Buttons seen: Approve and run test action, Reject exact action, Revise this occurrence, Stop new test actions, Stop outcome checks. Reject, the stop buttons and **Check original outcome** were not clicked. Approval needs a native session proof; chat text cannot approve (code, `container.py:163`). |
| 4.5 | Decision timing: quiet hours hold the buttons; expired reviews show metadata; refused actions can show zero calls. | **CONFIRMED (code)** | `EffectReview.tsx:181-188, 352-391`; strings present. Not exercised live. |
| 4.6 | The receiver is local and fake; no real mailbox, document provider or recipient. | **CONFIRMED (live + code)** | "These actions use a local test receiver" on screen; `fake_effect_receiver.py` header; the catalogue has only `message.send` and `document.update`. |
| 4.7 | **U2 study:** fixed offline comparison (Requests, HTTPX, `urllib.request`); four separate workers; does not use the responsibility title as the brief; no live sources; outputs `decision_report.md`, `comparison.csv`, `sources.jsonl`, `verification.md`; **Inspect source evidence**; downloads verified. | **CONFIRMED (live)** | C: **Start U2 study** completed in about two seconds with stages Learning fit, Access and limitations, Synthesis, Challenge, each run by `w_u2-learning/access/synthesis/challenge`. Verification block: "Mechanical checks: Passed; Substantive check: Fixture-supported; Human acceptance: Not recorded; Delivery: Owner download available; nothing sent externally." All four files downloaded. The report recommends **HTTPX QuickStart** for a "synthetic learner" with an **evidence cutoff of 2026-11-19** and states "Source records describe curated paraphrases, not network retrievals performed by this run." A search of all four files for "python course" or "two weeks" found nothing. The evidence panel lists recorded references with "retrieval details not recorded". Withdrawing one file's access was not exercised. |
| 4.8 | **Synthetic occurrences:** daily time and zone, quiet hours, grace, maximum uses, notice cap, expiry; named or reusable grant; test clock; pause, resume, revoke; result notice with **Acknowledge notice**; **Prepare fake notice**. No real clock. | **CONFIRMED (live, fixture only)** | D: the page says "The schedule and notice timestamps use the synthetic clock. The evaluation window uses real time." Synthetic time started at 2024-01-14 08:59. After authorizing a routine and advancing the clock file to 09:00 the slot was **admitted and completed automatically** ("Admitted / Complete · Schedule · Policy revision 1 · Download decision report · Notice available · Acknowledge notice · Prepare fake notice"). Result appeared in Inbox → Results. The Acknowledge click was made; the resulting history was not captured. **Not runnable on the real backend:** see correction C4. |
| 4.9 | **Governed memory:** propose, approve or reject, search, correct, delete, withdraw artifact access; no automatic reuse. | **CONFIRMED (live, fixture only)** | D: propose ("Awaiting approval", exact text, "Owner statement · Keep until removed") then **Approve memory** then "Active"; **Recall** "HTTPX" returned the entry; **Correct memory** and **Delete memory** appeared. Correct, delete and withdraw were not exercised. No automatic reuse: grep shows no responsibility import anywhere in the chat turn path (`executor.py`, context builder, agents); `memory_recall` is reachable only from the explicit owner search route (`responsibility_memory.py:68-75`). |

### 3.5 The "tomorrow" prompt and scheduling (contradicts claim 1.13)

Test: on environment A (default install, Responsibilities **off**) the stub was told to answer the marker prompt "SCHEDULE-TEST Compare three Python courses and bring me a plan tomorrow" with a `cron` tool call (`action: schedule`, `at: 2026-11-25T09:00`). A normal Coworker send was made from a blank Chat.

Result: a row was written to the scheduler database (`data/cron/jobs.sqlite3`, table `cron_jobs`): owner `chat:local-admin`, name "python course plan", next run 2026-11-25 09:00, message "Compare three Python courses and deliver a plan". Source: the built-in `cron` tool is always mounted in ordinary Chat (`tool_composition.py:269-275`, asserted by `tests/agents/chat/test_agent_loop.py:3897`; handler `deeptutor/tools/cron_tool.py`). No Responsibility record, Task Board card or grant was created.

What this means. The Coworker panel itself creates nothing. But the same send is an ordinary agent turn, and an ordinary agent turn can persist a scheduled task if the model decides to. The stub forced the call; a real model will choose it according to its own judgement. Accurate wording: **"the Coworker panel never creates a responsibility; ordinary Chat tools, including scheduling, apply as in main Chat."** The turn also mounts `write_memory`, `learning_update`, `web_fetch` and `github` (code).

### 3.6 Opening summary claims

| # | Claim | Verdict | Evidence |
| --- | --- | --- | --- |
| 6.1 | The Personal Agent promise (hand over an outcome, leave, return to verified work) has **no general path** from the floating chat to accepted, executed, verified work. | **CONFIRMED (live)** | Walked end to end (section 7): the request ended at "Waiting for execution support"; the only things that ran were a templated plan proposal and an unrelated fixed study. |
| 6.2 | An adult pilot carries a private study review through to a usable result. | **NOT VERIFIED (live)** | Code is real: `app/study_review.py` runs two model passes (draft, then independent verify), rejects quotes not found in the pinned messages, and marks a review ready only if every criterion is met. UI is real: "Select messages", "Review brief" (title, three editable criteria, "Private to you … Only you can view the saved review"), **Prepare review**, Inbox → **Ready**. The adult gate is an operator-written `adult_confirmed: true` in `study-review-pilot.json`, not an age check. **In this Linux run (E)** the review ended `stop_not_confirmed`, phase `drafting`, reason `stop_unconfirmed` about 80 ms after it started, and the backend logged `Study review worker could not advance (OperationalError)` twice at startup. The same ledger operations succeeded in isolation on a copy of the database. Root cause not isolated; the sandbox also reported an out-of-memory kill shortly before the attempt (several dev servers were running), so the result is inconclusive rather than a confirmed defect. In the repo's own harness the model is a canned reply, so even a pass proves orchestration, not model quality. Recorded passes are Windows only. |
| 6.3 | Ready and Offers are separate pilots with their own gates. | **CONFIRMED (live + code)** | E showed "Ready"; D showed "Study suggestions are unavailable." Gates are `study-review-pilot.json` and `learning-offers-pilot.json`, independent of `responsibility_lifecycle`. Offers were not run. |
| 6.4 | Work tools are "individually enabled tests". | **CONFIRMED (live)** | Each tool appeared only when its operator file and worker existed (planning needs the registration and a worker, test actions need effects plus a preparer, U2 needs four workers, occurrences and memory need their own files). |

## 4. Corrections to the audit text

| ID | Location in audit | Replace with |
| --- | --- | --- |
| C1 | "The initial on the launcher is an icon for AVEN Chat." | "The launcher is a blue circle with the initial C and the label Coworker." |
| C2 | "There is no saved responsibility, granted action, scheduled assignment, or tomorrow delivery from that send." | "The panel creates no responsibility or grant. Ordinary Chat tools still apply, and the built-in scheduling tool can create a scheduled task if the model calls it (shown live). That task is not a responsibility and is not tracked on the Responsibilities screen." |
| C3 | Section 3 "Usage and limits" numbers and five labels | State that limits and labels depend on store level: level 3 shows the five-label set; level 4 and above shows the Allowance set; the parent attempt limit is 4 / 8 / 24 for levels 3–4 / U2 / occurrences. |
| C4 | "Test routines and notices" | Add: occurrences and governed memory need an injected clock that only the evaluation fixture provides. On the real server their operator files make the whole feature unavailable. |
| C5 | "Why features may be absent" | Add: a non-admin account needs an administrator-assigned model; without it Chat is locked ("Your account doesn't have an LLM model assigned yet") and Coworker is not shown. Also: native login, one worker, no reload, and a restart are required. |
| C6 | Inbox table | "Inbox has Decisions, Results and Needs reconciliation. Results is shown as Ready when a study-review pilot exists. Offers is a link shown only when the Study Suggestions pilot is available." |
| C7 | Section 1 table | Mention **Keep my place**, **View tracked responsibilities** and the learning-offer preview in the panel. |
| C8 | "Closing can keep unsent text…" | Qualify: it survives minimise and reopen on the same page; a navigation to another route remounts the panel (code reading, untested). |
| C9 | "up to three progress checkpoints" | "three progress checkpoints plus the proposal (the page counts four)." |
| C10 | Evaluation setup | The user guide documents operator files for levels 1–4 only. `u2.json`, `occurrences.json` and `memory.json` are defined in code and the test harness but are not in `docs-for-user/responsibility-lifecycle-evaluation.md`. |
| C11 | Linux status | The guide says Linux was "source-reviewed, not run". This run exercised levels 1–5 (tracking through U2) on Linux successfully. Occurrences and memory ran in the fixture on Linux. The computer worksheet (N8) is Windows only and was not run. |

## 5. What needs improving in the product

Ordered by how much each blocks the Personal Agent promise.

| # | Gap | Evidence | Suggested direction |
| --- | --- | --- | --- |
| P1 | **No bridge from an accepted outcome to work on it.** `execution_supported` is hard-wired false; every admit and resume produces `waiting / execution_unavailable`. | Live; `lifecycle.py:155-157, 213, 243, 271` | Define the first real execution kind and an adoption step for plan proposals (today the plan has no accept, edit or run control). |
| P2 | **The Work tools ignore the user's outcome.** The U2 study always compares HTTP libraries for a fixed synthetic learner; the planner only templates the title into four tracks. | Live (U2 files contain no trace of the request) | At minimum label the U2 card "does not use your responsibility text". Better, drive the study from the scope. |
| P3 | **Chat scheduling bypasses responsibility governance.** A model can persist a scheduled job from a Coworker send with no notice in the panel and no entry in Responsibilities. | Live (section 3.5) | Show a visible confirmation in the panel when a schedule is created, or route scheduling through the responsibility lifecycle. |
| P4 | **Occurrences and memory cannot be enabled on the product server.** No clock is injected; the operator files make the whole feature unavailable rather than disabling one tool. No UI control moves the synthetic clock. | Live; `owner.py:405`, `container.py:298-305`, `evaluation_app.py:1327` | Fail soft per tool; decide whether a real clock is in scope. |
| P5 | **Enablement is fixture-grade.** Hand-written 0600 files in 0700 directories before first start; store level fixed at creation (no upgrade); two-hour window then 30-minute read-only; workers (planner, preparer, four U2) must be started and kept alive by an operator with sanitised environments; the shared secrets sit in plain files. | Live (setup); user guide | Supervisor plus an operator command; document every file. |
| P6 | **Silent absence when no model is granted.** Chat shows a lock page and Coworker is absent, with nothing pointing to the fix. | Live | Show the reason inside the launcher area or a first-run hint. |
| P7 | **Study-review pilot did not reach a ready result on Linux here.** | Section 3.6 | Reproduce with the repo's `study-review-browser` phase on a quiet host and capture the `OperationalError` text (the warning drops the message). |
| P8 | **Test debt.** `test_openapi_existing_paths_and_components_unchanged` pins 571/398 (actual 588/426); two listener tests use a double lacking `learning_offers`. The lifecycle test parametrises stale only for resume and revise (stale cancel verified here live). | pytest | Update pins; add a stale-cancel case. |
| P9 | **Conflict dialog offers no way to reload.** The pause/cancel confirmation disables confirm on a version change and shows text but no "Load latest" button (the revise form does have one). | Code, `ResponsibilityControls.tsx:50-52, 99` | Add the same action. |
| P10 | **Draft loss on route change** (claim 1.7). | Code reading only | Add a test; consider persisting the draft per conversation. |

## 6. Notes on method limits

- Voice record and playback, Cancel response, quiet-hour and expiry holds, **Reject**, **Check original outcome**, memory **Correct/Delete/Withdraw**, worker kill and recovery, and Study Suggestions were **not** exercised live. They are marked "code" above and rest on source and the passing vitest and pytest cases.
- Environments C, D, E use synthetic accounts bootstrapped by the repo. Their random passwords and the worker secrets were kept in the temporary run directories and are not reproduced here.
- The stub model proves the path around the model, not model quality or model judgement.
- The shared sandbox hit its memory limit while several dev servers and the test suites ran; one frontend (env A) was restarted, and the study-review result (6.2) is flagged accordingly.

## 7. The end-to-end journey, as actually experienced

Environment C, user `alice`, workspace "Tracking".

| Step | What the user did | What happened |
| --- | --- | --- |
| 1 | Opened Chat, then **Coworker** | Panel: "Ready · stub-model", plus Draft a responsibility and View tracked responsibilities. |
| 2 | Typed "Find a Python course I can finish in two weeks" and pressed Send | New saved Chat opened; the reply (echo from the stub) shown in panel and page. |
| 3 | **Use this reply as a starting point** | Responsibilities page with an empty review form and the reply as a collapsed reference. |
| 4 | Entered title, outcome, two criteria; **Accept and track** | "Tracking accepted"; **Waiting for execution support**; "work has not started". |
| 5 | Opened **Work tools** | A worker had already produced a four-track plan proposal, "not adopted", no action offered. Usage panel showed Tries 8, Test units 40. |
| 6 | **Start U2 study** | Done in about two seconds. A decision report recommending HTTPX for a synthetic learner, unrelated to the request. |
| 7 | **Prepare a test action**, review, **Approve and run** | One fake message "sent" to a local receiver: 1 call, 1 unit, 4,033 bytes. The responsibility stayed waiting. |
| 8 | Pause, revise while paused, resume, cancel | Each worked with confirmation and version bumps; ended Cancelled with only Revise offered. |
| 9 | Looked for the result of the original request | None exists. No plan for "a Python course", no options, no day-by-day plan. |

**Conclusion of the journey:** the product reliably records, tracks, controls and audits an outcome. It does not produce it.

## 8. How to reproduce

Run from the repository root with the merged branch. The scripts used live only in the session scratchpad and are not committed; the commands below are what they did.

```bash
pip install -e ".[server]" pytest-asyncio httpx
(cd web && npm ci --no-audit --no-fund)
```

1. **Stub model.** Any OpenAI-compatible server on a local port that echoes the last user message. Configure it with `deeptutor config apply` (`provider: custom`, `base_url`, `api_format: openai_chat`).
2. **Default install (env A).** `deeptutor init --non-interactive`, apply the model, run `python -m deeptutor.api.run_server`, then `node scripts/dev.mjs --webpack --hostname 127.0.0.1 --port <p>` in `web/` with `BACKEND_PORT`, `NEXT_PUBLIC_API_BASE`, `DEEPTUTOR_API_BASE_URL`.
3. **Evaluation (env C and D).**
   - Create a home directory named `aven-evaluation-<x>` directly under the temp dir, containing `.evaluation-owner` with its own name and **no trailing newline**, and set `TMPDIR` so the check passes.
   - Write `data/user/settings/system.json` with `responsibility_lifecycle: {mode: evaluation, profile: evaluation-v1}`, `backend_workers: 1`, ports, and `auth.json` `{"enabled": true, "cookie_secure": false}`.
   - `python tests/responsibility/evaluation_app.py bootstrap --listener-port <p> --handoff --effects --u2` (real server). For occurrences and memory use `--n7` and **serve with the fixture**: `python tests/responsibility/evaluation_app.py serve --port <p> --n7`. On the real server `--n7` makes the feature unavailable.
   - Real server: grant each synthetic user a model as an administrator: `PUT /api/multi-user/users/<uid>/grants` with `{"grant":{"models":{"llm":[{"profile_id":"…","model_ids":["…"]}]}}}` (note the key is `model_ids`, a list).
   - Start workers from empty directories with `env -i`, `PYTHONPATH`, `AVEN_WORKER_ID`, `AVEN_WORKER_SECRET` (from `handoff-fixture.json`) and `AVEN_LISTENER_PORT`: `python -m deeptutor.workers.synthetic_planner`, `synthetic_effect_preparer`, and four `synthetic_u2` ids (`w_u2-learning`, `-access`, `-synthesis`, `-challenge`). Use the planner and preparer under different ids.
   - Advance the synthetic clock (fixture only): write the new ISO time to a temporary file and rename it over `<home>/occurrence-clock`.
   - A second Next dev server needs its own `DEEPTUTOR_NEXT_DIST_DIR`, and Next rewrites `web/next-env.d.ts` and `web/tsconfig.json` (restore them afterwards).
4. **Tests.** `cd web && npx vitest run tests/companion tests/responsibilit tests/study-review tests/learning-offer tests/sidebar-defaults`; backend with a fresh `aven-evaluation-*` home: `python -m pytest tests/responsibility --confcutdir=tests/responsibility --require-qualified-storage -q`.
5. **Stale-version probe.** `POST /api/responsibilities/v1/commands?dt_workspace=<id>` with `{"protocol_version":"1.0","command_id":"<uuid4>","command":{"operation":"cancel","responsibility_id":"<id>","expected_record_version":1,"expected_scope_version":1,"expected_control_version":1}}` against a record at version 2 returns `rejected / version_conflict`.
6. **Scheduling probe (section 3.5).** Make the stub return a `cron` tool call for a marker phrase, send the phrase from Coworker, then read `data/cron/jobs.sqlite3`.
