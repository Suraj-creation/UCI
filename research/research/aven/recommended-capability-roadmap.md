# Recommended Capability Roadmap for AVEN

**Reviewed** 2026-11-21 · **Inspected checkout** `work` @ `f37c3fd4a74184788caaf6083b1c0565d0221908` (product code unchanged since `b16f374f`). Revised after the November 21 review: stronger Milestone 0, an enforced run envelope, explicit status semantics, withdrawal rules, learning-evidence rules and a narrower first design pass. This roadmap sets the build order and the architecture for each step. Evidence is in the [gap analysis](agent-capability-gap-analysis.md). The experiences are in the [Coworker product and UX spec](coworker-product-and-ux-spec.md). Current behavior is in the [implemented capabilities](../aven-coworker-implemented-capabilities.md).

## Recommended order and why it changed

The [implementation plan](coworker-implementation-plan.md) maps the release sequence to the current code and verification checkpoints. It also records the remaining Paper artboards.

The following design rationale is from the November 21 roadmap review. The status column below reflects the code through `d372af20d`.

The previous hypothesis for the first milestone holds: a user selects one learning session, accepts a private study review, and receives a verified outcome that survives an interruption and resumes on another browser. The code trace and the review change four things about how to get there.

1. **The first milestone is larger than it looked.** Acceptance saves tracking scope only. Every work tool depends on that non-executing state. Routines, memory and the worksheet run only in the test harness. Learners are excluded. So Milestone 1 needs an execution policy, server-only run transitions, a run executor, a pinned source, a result document, owner closure, persisted origin and resume targets, and a durable pilot profile ([gap §1.3](agent-capability-gap-analysis.md#13-what-has-to-change-for-a-learners-own-outcome-to-run-and-complete)). It stays first because every later milestone reuses these pieces.
2. **Interactive review offers do not need background execution.** An offer whose choices open an ordinary review turn (**Recap first**, **Try 3 questions**) needs only a scoped evaluator, an offer store and a card. So shadow evaluation starts **in parallel** with Milestone 1. Visible interactive offers open the existing Mastery flow and come back through the offer list and the Mastery objective, so they **do not depend on resume targets or any Milestone 1 surface**. Shadow mode validates eligibility and timing only; learner response and retention need a visible pilot with a holdout. The offer that prepares a background review waits for Milestone 1.
3. **A safety fix comes before any CLI work.** My Agents runs local CLIs with the server OS user’s logins and autonomous defaults, for any non-learner account (GAP-45). An admin entitlement alone does not fix it, because the run would still use the shared server identity. Shared-host execution is disabled by default in multi-user deployments, the gate sits at execution, and a runner is enabled only after per-user isolation is qualified. This ships separately from Coworker, now.
4. **The accepted brief must be an enforced boundary, and every status must say what it proves.** The executor runs inside a server-built run envelope (one source revision, an explicit tool allowlist, private output) rather than ordinary per-turn tool composition. Run outcomes (**Ready to review**, **Partial result available**) are separate from owner decisions (**Completed**, **Accepted as partial**), and **fenced** is separate from **stop confirmed** ([spec §2.2a](coworker-product-and-ux-spec.md#22a-what-each-status-proves)).

| Order | Implementation status | User outcome | Depends on | Main reuse |
|---|---|---|---|---|
| **0 (now, separate)** | ✓ Done — shared-server safeguard and bounded local stop | In multi-user deployments, no CLI runs under the shared server identity; every run has a timeout and a verified stop | — | Subagent router, consultation tool, process runner |
| **1** | ✓ Done — one-source adult pilot. Pending cohort latency and usage evidence | A private study review from one source that finishes and opens at the same place on another browser (conversation card and Inbox → Ready) | — | Responsibility owner, leases, receipts, U2 run and artifact skeleton, `TurnEngine`, Book `ChatSelection`, Mastery and Reading sources |
| **2a (parallel with 1)** | ✓ Done — shadow evaluator. Pending labels and timing results from consenting participants | Offers computed in shadow mode, measured and labeled | — | Mastery queue, Practice store, occurrence policy rules |
| **2b** | ✓ Done — scoped Windows-checked pilot for Mastery and Practice. Pending packaged Linux and learner outcomes | Visible suggestions with reason, snooze, dismiss, stop and correction, opening the exact Mastery objective or Practice question | 2a eligibility and timing targets only | Offer card patterns, Mastery tools, override and void paths |
| **1b** | ✓ Done — browser Continue for chat and private reviews. Pending physical phone check and additional work kinds | **Continue** card and resume targets across all work | 1 | Resume target table |
| **2c** | Pending — accepted prepare-for-later brief and additional sources | An offer that prepares a review for later | 1, 2b | Experience B brief |
| **3** | Pending — contextual research, canonical result and reviewed editions | Research from an earlier conversation; one canonical result exported to PDF and DOCX, then editions | 1 (executor, result, return) | Deep Research phases, citation ids, python-docx, reportlab, python-pptx, LibreOffice preview |
| **4** | Pending — per-user host, qualified adapter and identity-bound resume | Delegate to Codex on a qualified host and return to the same session and result | 0, 1 | Codex adapter, NDJSON stream, work item and receipts |
| **5** | Pending — policy approval, live effects, linked delivery and rollout | Learner route, educators, institutions, one real provider effect, self-delivery channel, daily brief, templates | 1–3 and policy decisions | Learning grants, guardians, exact approval, delivery receipts |

## Milestone 0 — Close the My Agents exposure (GAP-45)

- **Disable shared-host CLI execution by default when auth is on (multi-user).** A local CLI would otherwise run as the AVEN server OS user with its full environment and CLI logins ([`process.py:74-83`](../../../deeptutor/services/subagent/process.py)). Single-user deployments with auth off keep today’s behavior.
- **Enforce the gate at execution, not only at connection time.** Both the My Agents message route ([`subagents.py:178`](../../../deeptutor/api/routers/subagents.py)) and the chat consultation tool ([`tools.py:167`](../../../deeptutor/capabilities/subagent/tools.py)) call `backend.consult`. Put the check in one place both paths pass through (the backend dispatch or the process runner), so no caller can bypass it. Remote backends with their own credentials (Hermes remote) are outside this gate.
- **An admin entitlement is necessary but not sufficient.** Enabling a local runner for an account also requires a qualified per-user isolation: a separate OS user or container, a scrubbed environment, and a credential home owned by that person. Until one is qualified, multi-user deployments show local CLIs as **Not available on a shared server**.
- **Timeout and independently verified stop.** Start each process in its own process group with a per-run timeout. On stop, signal the group, then confirm that no process in the group remains before recording **Stopped**; otherwise record **Stop not confirmed**. Today only the direct child is signalled and the exit is not checked ([`process.py:133-150`](../../../deeptutor/services/subagent/process.py)).
- Don’t store session ids for ephemeral Codex runs. Store the adapter version and the host with each session id.
- Verify whether the admin’s `PUT /settings` applies to other users. If it doesn’t, make deployment-wide settings actually global, or change the label.
- Tests: denial on both the message route and the consultation tool in multi-user mode, process-tree stop with a grandchild, timeout, ephemeral resume refusal, settings scope across users.

**Rollback:** retain the shared-host refusal. A future qualified runner needs its own enable and disable control, including access and stop verification.

## Milestone 1 — A private study review that finishes and follows you

**Outcome.** On a laptop, the user selects messages from one AVEN conversation and accepts **Prepare review**. They close the laptop. On a phone, the status card in the originating conversation and Inbox → **Ready** open the same verified result. The user marks it complete, accepts a partial result, or asks for changes. The **Continue** card follows in step 1b ([spec §4](coworker-product-and-ux-spec.md#4-experience-b--prepare-a-study-review-from-one-session-first-milestone), [§3](coworker-product-and-ux-spec.md#3-experience-a--continue-on-another-device)).

### Architecture

#### A1. Run executor: extend the owner, reuse the turn engine

| Option | Strength | Weakness | Verdict |
|---|---|---|---|
| **Reuse** U2 workers | Proven leases and checkpoints | Stdlib-only, no provider, recompute-to-verify; fixed corpus | Not suitable |
| **Extend** (recommended) | An in-app executor claims a run from the owner, enters `user_context` for the account **and** workspace, applies the learning envelope, calls existing capabilities through `TurnEngine`, and reports checkpoints under the owner lease | Runs in the app process. Needs a concurrency cap and restart reclaim. | **Choose.** Reuses `TurnEngine`, policy, model selection and the usage ledger. The owner remains the single writer. |
| **New component**: a provider-capable out-of-process worker | Process isolation | New egress, credential and import-linter rules. Duplicates turn plumbing. | Revisit when multi-instance hosting or heavy jobs require it |

**Run envelope (enforced boundary).** Entering the right account and workspace is not enough, because ordinary per-turn composition adds always-on tools such as `write_memory`, `learning_update`, `web_fetch`, `github`, `ask_user` and `cron` ([`tool_composition.py:180-200`](../../../deeptutor/agents/_shared/tool_composition.py)). At acceptance the owner stores a run envelope: the one pinned source revision, an explicit tool allowlist, the allowed operations (write one private result to this work item) and the audience (the owner). The executor composes tools in exclusive mode from that allowlist and suppresses every always-on tool. Every source read and every write is checked against the envelope. Access is checked at admission, claim, each read and publication. If access changes after drafting and before publication, the draft is sealed, never shown or cached, and the work item is **Blocked — access changed before this review was finished** ([spec §4.3a](coworker-product-and-ux-spec.md#43a-the-accepted-brief-is-an-enforced-boundary)).

The executor follows the cron pattern for re-entering a user’s scope ([`cron/executor.py:133-145`](../../../deeptutor/services/cron/executor.py)). It must also pin the workspace, and it must apply `apply_learning_policy` whenever a learning policy exists. Cron does neither of these explicitly today. Leases come from [`leases.py`](../../../deeptutor/services/responsibility/leases.py). The run, stage, attempt and artifact tables follow the U2 shape ([`u2_store.py`](../../../deeptutor/services/responsibility/u2_store.py)), without the fixture functions.

#### A2. New responsibility schema level

- **Scope.** The scope gains:
  - `execution_policy` (`tracking_only | study_review_v1`)
  - `origin` (conversation id, message ids, turn id)
  - `sources[]`: a typed reference with a revision and a digest
  - `destination`: private to the owner
- **Transitions.** Server-only transitions `begin_run`, `checkpoint`, `close_run(outcome: ready | partial | failed, result, evidence)`, `fence_run` and `confirm_stop`, plus owner commands `mark_complete` (ready only), `accept_partial` (partial only), `request_changes` and `reopen`. Cancel records the fence at once and reaches `cancelled` only after `confirm_stop`.
- **Envelope.** `run_envelope` (source refs, tool allowlist, operations, audience, limits) is stored with the scope revision and is immutable for that revision.
- **Planning intent.** `planning_intents` gains `queued`.
- **Compatibility.** Existing levels stay read-only and keep their tests. The fresh-only rule is honored by creating a new level. Migration is a [decision](coworker-product-and-ux-spec.md#12-decisions-that-need-more-evidence) (D-2).
- **Rollback.** Turn `pilot` mode off. No new runs are claimed; active runs are fenced; usage for in-flight steps stays held until each stop is confirmed or settled by late evidence. Then new records become read-only, and existing evaluation profiles are untouched.

#### A3. Result document v1

Generalize the Book engine’s `Block` and `SourceAnchor` into an owner-scoped result with these parts:

- `result_id` and `revision`;
- sections, claims carrying citation ids, values, tables and question blocks;
- stored in the new level alongside digest-checked derived files (the `u2_artifacts` pattern).

The edit revision token prevents silent overwrite. Markdown is the only export in Milestone 1.

#### A4. Verification and closure

- **Automatic checks:**
  - schema check (question count, answers present);
  - grounding check (every claim cites a selected source span);
  - a criterion check by an independent pass (the U2 challenge stage is the structural precedent).
- **Run outcome.** The run ends `ready` (**Ready to review**), `partial` (**Partial result available**, with the unmet criteria) or `failed` (**Couldn’t finish**, with a reason). The parent stays open until the owner decides.
- **Owner closure.** **Mark complete** sets `completed`. **Accept as partial** sets `partially_completed`. Neither is ever set by the run. This replaces the fixed `human_acceptance: not_recorded`.
- **Cancellation and cost.** A cancel fences at once (no new step) and confirms the stop separately. Usage reserved for the in-flight step stays held until the stop is confirmed or evidence arrives, using the existing held-unknown accounting.

#### A5. Return and continuity

- **Resume targets (step 1b).** A server table keyed by account and workspace, holding ids and view only, never text. Not needed for the first slice’s two entry points.
- **Receipts.** `GET /commands?status=unresolved` lists the principal’s unresolved receipts, so any device can check them.
- **Live updates.** The web chat subscribes to `subscribe_session` so an idle tab learns of new turns.
- **Login return.** The device handoff link carries `next`.
- **Inbox.** A new **Ready** item kind. The originating conversation gets a status card created from `origin`.
- **Withdrawal and revocation.** The same rule on every surface: an updated source keeps the result visible with an older-version label; a withdrawn source or revoked permission hides protected excerpts and derived content (including card text, Inbox and search snippets, and cached previews) until policy resolves access ([spec §2.5](coworker-product-and-ux-spec.md#25-source-change-withdrawal-and-revocation-on-every-surface)).

#### A6. Pilot profile and accounting

- **Pilot mode.** A `pilot` mode with a durable profile (explicit start, end and retention; no 2‑hour window) and a cohort entitlement per account. It does not use the UID allowlist.
- **Learners.** The learner exclusion is unchanged.
- **Accounting.** Accounting maps token and cost units from the [usage ledger](../../../deeptutor/services/llm/usage_ledger.py) onto run reservations. Exhaustion pauses the run with a named reason.

### Acceptance

| Case | Required behavior |
|---|---|
| **Lost response (saved)** | AVEN saves the admission and the response is dropped. **Check saved result** from the other browser returns the same work item. A replacement admission is held until it resolves. |
| **Request never reached AVEN** | The admission request is dropped before AVEN reserves it. The other browser shows nothing pending. The originating device shows **Not sent — Try again** and resends with the same command id, producing one work item. |
| **Access changed before publication** | Revoke access after the draft exists and before publication. The draft is sealed and never shown, cached or exported. The item shows **Blocked — access changed**. |
| **Envelope violation** | A run attempts a second source, a memory write or a web fetch. The owner refuses it and logs it; the run continues or fails without the extra access. |
| **Cancel during a step** | **Stopping…** appears at once; **Cancelled** only after the stop is confirmed. Usage for that step stays held until then. |
| **Stale scope** | Revising on the phone while the laptop confirms gives the laptop `version_conflict` and **Load latest version** with its edits kept. A run admitted for revision 1 is fenced when revision 2 is accepted. |
| **Access loss** | Revoking workspace access between admission and claim gives **Blocked — access lost**. Nothing is read. Both devices hide the item. |
| **Source withdrawn** | Withdrawing the source after acceptance blocks at claim with a named reason. If it happens after the result exists, the result, card and Inbox item keep only title, status and the withdrawal notice; excerpts and derived content are hidden. An updated (not withdrawn) source keeps the result visible with an older-version label. |
| **Worker restart** | Killing the executor mid-stage reclaims the run under a new lease after expiry, keeps completed stages, reruns the interrupted stage once, and shows both attempts in Activity. |
| **Duplicate trigger** | Submitting the same admission twice (same `request_id`) gives one work item and an alias receipt. Replaying an executor checkpoint gives one stored checkpoint. |
| **Partial or unverified result** | A result failing one criterion is **Partial result available** with the gap named; it becomes **Accepted as partial** only on the owner’s action. A result with no supported claims is **Couldn’t finish**, never **Ready**. |
| **Cross-device** | The conversation card and Inbox → **Ready** open the same result revision on a second signed-in browser. A foreign-account attempt is refused. |
| **Evidence** | Packaged browser runs on Linux and Windows, plus one physical phone. Budget and latency are reported for the pilot cohort. |

**Gap coverage:** GAP-14, GAP-17, GAP-20, GAP-22–24, GAP-27 (partial), GAP-36, GAP-37, GAP-47 (v1), GAP-52, GAP-53.

### Step 1b — Continue everywhere

The **Continue** list uses native conversation, work, decision and private review owners. The signed-in user can keep a message and branch or a section of one exact review revision. A visible idle Chat discovers active work and uses the existing replay. The device sign-in link carries the saved destination. The Chat origin, Inbox → Ready and Continue must identify the same result revision. Continue and its device link preserve the saved section. The notification entry point belongs to GAP-40, and generic Outputs remains scoped to the responsibility types supported by the existing owner. [Product spec](coworker-product-and-ux-spec.md#3-experience-a--continue-on-another-device) · [Build and acceptance](coworker-implementation-plan.md#step-1b--continue).

## Milestone 2 — Proactive, adaptive learning help

### 2a. Shadow evaluation (in parallel with Milestone 1)

The first pilot implementation uses the scoped V1 offer store and the native Mastery and Practice readers. It merges a Practice mistake into a due Mastery objective when the two have a trusted native assessment link. The underlying schedulers own their original records. Shadow mode can collect suppression and eligibility evidence under the learner's consent. [Implementation and rollout boundary](coworker-implementation-plan.md#step-2a-and-2b--study-suggestions).

- **Evaluator.** A scoped evaluator (GAP-46) runs for opted-in pilot accounts. It reads Mastery due reviews and Practice due mistakes from the stores, with no model call. It writes `proposed` or `suppressed` offers with reasons, but shows nothing.
- **Dedupe.** The dedupe key is `(account, workspace, kind, signal ref, signal revision)`. A cross-path due query or an index may be needed, because Mastery state is JSON ([gap §2.1](agent-capability-gap-analysis.md#21-signals-the-learning-platform-already-produces)).
- **Labeling.** Label a sample for relevance and timing, and compare against what learners did themselves. Shadow mode validates **eligibility and timing only**. Decide D-4: one scheduler, or a merged view.

### 2b. Visible interactive offers

The initial visible pilot opens an exact objective report or Practice question using the existing learning routes. The operator can keep the pilot in shadow, and the visible phase retains an assigned holdout. A targeted recap, fixed exercise sequence, and learning-outcome measurement each have separate acceptance criteria.

- **Surfaces.** The offer card, the reason disclosure, snooze, dismiss, **Stop offers like this**, and the correction sheet ([spec §5.1–§5.4](coworker-product-and-ux-spec.md#5-experience-c--proactive-adaptive-learning-help)).
- **What the choices open.** Choices open ordinary review turns or the existing Mastery review flow. No resume target is needed: the way back is the offer list and the Mastery objective.
- **Learning evidence.** Answers given before any hint or reveal are independent attempts. Answers after a hint, worked example or **Show answer** are recorded as practiced with help, using the distinction Mastery already makes ([`policy.py:110-130`](../../../deeptutor/learning/policy.py)). A recap, a revealed answer or **I already know this** changes only the review experience or the offer preference. Changing mastery or an existing assessment needs its own explicit, eligible action ([spec §5.3](coworker-product-and-ux-spec.md#53-the-adaptive-review-session)).
- **Visible pilot.** A visible pilot with a randomized holdout measures learner response and **unaided recall on a later check**, alongside completion, dismissals and stops.
- **Corrections.** Corrections use the override and void paths and never rewrite history.
- **Rules.** Real clock, time zone, quiet window, daily cap and freshness. This reuses the occurrence policy *rules* without the synthetic clock.
- **Cohort.** Adult pilot accounts first. Learner accounts only after the learner route ([gap §4.5](agent-capability-gap-analysis.md#45-cohort-and-learner-policy-route)) is approved and tested.

### 2c. Prepare-for-later offers and more signals

- **Prepare for later.** **Prepare a review for later** opens the Milestone 1 brief.
- **More signals, in this order:**
  1. recurring mistakes;
  2. interrupted sessions;
  3. revised reading material;
  4. explanation-format offers;
  5. exam and study plans, once learner-declared dates exist (GAP-48, D-12).
- **Daily brief.** The daily brief (GAP-33) comes after two signals prove useful, with **Plan around the time I have** (GAP-51) as its main action.
- **Expansions.** Teach-back with a later unaided check (GAP-49), and **show what changed and what it affects** (GAP-50) once result documents exist ([spec §5.11](coworker-product-and-ux-spec.md#511-expansions-after-the-first-offers)).

### Acceptance

- A replayed signal gives one offer.
- Snooze and dismiss create no work and no messages.
- Each suppression reason is visible in offer history.
- A correction changes later offers and leaves history intact.
- A guardian disablement (learner route) stops evaluation and hides open offers on both devices.
- Usefulness is measured as in [spec §5.7](coworker-product-and-ux-spec.md#57-measuring-usefulness): eligibility and timing against the shadow baseline; response and unaided recall against the visible holdout.
- A revealed answer or **I already know this** never changes a mastery level by itself.

**Gap coverage:** GAP-09–13, GAP-16, GAP-28, GAP-32, GAP-33, GAP-46, GAP-48–51.

## Milestone 3 — Contextual research and reusable results

- **Research brief.** The research brief ([spec §6](coworker-product-and-ux-spec.md#6-experience-d--research-a-concern-from-an-earlier-conversation)) is a new execution policy `research_brief_v1`. Its fields: selected passages as `ChatSelection`, the stated concern, the question, what would settle it, allowed sources, **Ask me before** rules and a budget.
- **Executor.** The executor runs Deep Research phases with the confirmed outline as the plan. It checkpoints per block and keeps citation ids stable. `DeepResearchRequestConfig` gains a context-selection field. Today it is `extra="forbid"` and the pipeline never reads conversation history ([`request_config.py`](../../../deeptutor/agents/research/request_config.py)).
- **Result document v2.** Adds claim-to-citation records, conflicts, **Couldn’t check** sources and **Still open** items.
- **Renderers.** Deterministic renderers read a stored revision: DOCX first (python-docx), then PDF (reportlab), then PPTX (python-pptx). Each render job is idempotent on `(revision or edition, format, options)` and retries without re-research. Accessibility checks run per render.
- **Editions.** Coverage is computed from claim, value and table ids. The owner approves an edition before it renders.
- **Policies.** Withdrawal and revocation follow spec §2.5 on every route, including cached previews; each exported file carries its revisions and a notice for copies that leave AVEN. D-7 decides only whether an institution may allow continued downloads after withdrawal. Phone preview uses LibreOffice where present.

### Acceptance

- Resume after leaving a device and after an executor restart.
- Conflicting and unreadable sources are disclosed.
- PDF and DOCX from one revision have identical claims, numbers and citations.
- A PPTX edition’s coverage matches its contents.
- A failed render retries alone.
- A withdrawn source follows the policy on every route.

**Gap coverage:** GAP-14, GAP-19, GAP-24, GAP-29, GAP-30, GAP-39, GAP-47.

## Milestone 4 — User-authorized CLI delegation

- Add the adapter capability manifest, host registration with an online state, and an account-fingerprint probe ([spec §8.7](coworker-product-and-ux-spec.md#87-adapter-contract-proposed-extensible)).
- **First path:** Codex CLI on a personal host where AVEN runs as the same person. Add a minimum version, a login-status probe, `turn.completed` usage capture, a per-job folder and sandbox, a process-group stop with a confirmed exit, and a changed-files manifest.
- Bind the work item to its job: host, adapter version, account fingerprint, folder and external session id. Block resume on any mismatch. Never fall back to another host or account.
- **Later:** an outward-connecting host agent for hosted AVEN (D-9) and approved cloud environments. Then Claude Code, once a non-bypass permission mode is qualified. Antigravity is the consumer path to investigate. Gemini CLI is qualified separately, only for customers with eligible enterprise or paid API-key access, since Google retired individual, Pro and Ultra access on 18 June 2026 (D-10).
- **Hand a question to a person** (GAP-43) uses the same exact-review pattern for audience and content, after a self-delivery channel exists.

### Acceptance

- Connect, start, reopen from the phone and resume the original session.
- A stop is confirmed.
- An account change blocks the resume.
- An offline host waits and never reroutes.
- Another AVEN account cannot see the connection.

**Gap coverage:** GAP-06–08, GAP-15, GAP-17, GAP-21, GAP-31, GAP-45.

## Milestone 5 — Widen by cohort, provider and channel

- **Learner route.** Grant-scoped work and offer kinds, guardian enablement, in-app only for younger learners, no web, assigned material only (D-5). Decide first: ages 16–17 and unknown age (D-13), who grants permission (D-14), and visibility of shared results after membership changes (D-15).
- **Educator role and templates.** An enforced class-scoped role (D-11) and versioned templates (GAP-42).
- **Institutions.** Admin policy per cohort, retention, export and reset (GAP-41), and offboarding (GAP-26).
- **Self-delivery channel.** Web Push or email to self, with receipt states and per-kind preferences (GAP-40, D-8).
- **Real provider effects.** One real provider effect, only for a concrete outcome, through the existing exact-approval owner (GAP-01–05, GAP-25).
- **Broader computer use.** Only with its own qualification (GAP-07–08).

## Architecture summary

| Gap area | Reuse | Extend | New component (why) | Compatibility and rollback |
|---|---|---|---|---|
| Execution | `TurnEngine`, policy, usage ledger | Owner leases and attempts; executor in-app | — (no new process until isolation requires it) | Pilot mode off makes records read-only |
| State | Lifecycle relation, receipts | New schema level with execution policies | — | Old levels read-only; D-2 |
| Continuity | Turn replay, submission ids, version conflicts | Origin on scope, receipt listing, session subscription, `next` on handoff | Resume target table (cross-object pointer with no current owner) | Additive tables; the UI falls back to today’s behavior |
| Offers | Mastery and Practice stores, occurrence rules | — | Evaluator and offer store (durable per-user state outside requests) | Opt-in per kind; evaluator off by flag |
| Results | Book blocks and anchors, `u2_artifacts` pattern | — | Result document and render jobs (revision identity and idempotent rendering do not exist) | Markdown export always available |
| CLI | Adapters, stream parsing | Execution gate on every consult path; process runner (group stop, verified exit, timeout); sessions (version, host, fingerprint) | Per-user isolated runner; host registry (placement and online state) | Shared-host execution off in multi-user mode; single-user unchanged |
| Run boundary | Owner access checks, tool composition flags | Exclusive tool composition with suppressed auto-mounts | Run envelope stored per scope revision | Envelope required for every new execution policy |
| Cohorts | Learning grants, guardians | Grant fields for work and offer kinds | Educator role (if D-11 chooses it) | Kinds default empty |

## Rules that protect users and stay

- The learner exclusion on the general surface.
- The learner turn envelope and material allowlist.
- Native auth and the per-operation access recheck.
- Exact approval with a TTL and one-time use.
- Unknown outcomes stay unknown.
- Real-cost work requires accounting.
- Single-writer SQLite durability for the pilot.

The changeable defaults, and how each step changes them, are listed in [gap §5](agent-capability-gap-analysis.md#5-rules-and-defaults-that-limit-the-experience).
