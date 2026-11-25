# R6: prior design programme, decisions and constraints

Investigator report for the personal learning agent architecture. Written 2026-11-25 for the architect, who should not need to reread the sources.

- **Code under analysis:** `d5c45ac98` on `work`. This is `b63d235e9` plus the handoff docs.
- **Programme under analysis:** `spec/egm/persistent-personal-agent/` (about 214 files). This covers the decision records D01–D14 and their follow-ups, the slice owner receipts (S2/S3/S4), the companion and slice approvals, the acceptance plan, the ledger, the Coworker programme and the implementation records up to 2026-11-25. It also covers three research documents: `recommended-capability-roadmap.md`, `coworker-product-and-ux-spec.md` and `agent-capability-gap-analysis.md`.

**Evidence tags.**
- [code]: read in source at HEAD.
- [test-run]: I ran the test.
- [test-exists]: the test is in the repository but I did not run it.
- [doc]: stated in a programme or research document only.
- [inference]: my own reasoning.

Most programme "passes" are **controlled-fixture** evidence: synthetic accounts, a fake receiver, a synthetic clock or a frozen corpus. None of them is evidence that a live capability works in a deployed topology. I label each one by that level.

**Environment gap.** This container has no `fastapi` or `httpx`, and its pytest lacks pytest-asyncio. As a result, `pyproject.toml` fails with `Unknown config option: asyncio_default_fixture_loop_scope`. No `tests/responsibility/*` case could run. Command: `python -m pytest -c /dev/null tests/responsibility/test_study_review_ledger.py …` gave `ModuleNotFoundError: No module named 'httpx'` at fixture setup. I ran one direct storage probe instead (see M1). Python is 3.13.18 and SQLite is 3.53.1.

---

## 1. Decision register

**Status key.**
- **OA (owner-approved):** an explicit owner quote is recorded in a receipt.
- **P (proposed):** design or research text with no located owner receipt.
- **S (superseded):** replaced by a later receipt.
- **R (retained alternative):** explicitly not selected, but kept for reconsideration.

D01–D14 are *design directions*. Every receipt says it is "not implemented/qualified behavior". The column "Implemented at HEAD" therefore reports what the code does today.

### 1a. Architecture decisions D01–D14 and follow-ups (`drafting/decisions/`)

| ID | Decision (essence) | Status | Date | Constrains | Implemented at HEAD? |
|---|---|---|---|---|---|
| D01 | **Independent responsibility admission.** One canonical commit holds the responsibility, accepted scope and initial revision, idempotency identity, initial lifecycle state, durable dispatch eligibility and projection intents before the accepted receipt returns. Conversation or card success never substitutes. | OA | 2026-11-04 | storage, dispatch, UI | **Yes, for tracking parents.** The owner and ledger issue a receipt per command, the parent relation is in `lifecycle.py:34-51` and planning intents in `ledger.py:1564` [code]. **No for the study-review pilot.** Its items use a separate store and do not create parents (M1). |
| D02 | **Host-dependent persistence and recovery.** Preserve accepted work within the qualified boundary. Never claim progress while the host is down. Show last observed state, freshness and execution availability. | OA | 2026-11-04 | deployment, UI | **Partial.** Stale-cut and read-only UI handling is in the gap audit §Local implementation [doc]. General execution does not exist (`waiting / execution_unavailable`, `effects_store.py:343`) [code]. |
| D03-B | **Dedicated embedded responsibility ledger.** It owns responsibilities, scope and revisions, receipts, lifecycle and control, dispatch eligibility, assignments and attempts, reservations, effects and delivery obligations. | OA | 2026-11-04 | storage | **Yes:** `responsibilities.sqlite3` (`owner.py:72,378`, `config.py:112`) [code]. |
| D03 access | **Ledger-owning UCI process mediates all access.** Workers never open storage, including for polling. | OA | 2026-11-05 | storage, transport, security | **Yes for U2, handoff and effects workers:** they use the loopback HMAC listener (`api/responsibility_worker_listener.py:3,51`) [code]. The **study-review executor** runs in-process and opens its own SQLite file directly (`study_review_ledger.py:273`) [code]. |
| D03 engine | **SQLite relational ledger.** LMDB is retained as an alternative. | OA (via an owner-supplied handover) | 2026-11-07 | storage | **Yes** [code]. |
| D03 profile | **WAL with `synchronous=FULL`,** plus checkpoint, WAL and backup coordination. Rollback DELETE/EXTRA journal is retained only for reconsideration. | OA | 2026-11-07 | storage, deployment | **Yes, canonical ledger:** `ledger.py:898-900` sets WAL, FULL and `wal_autocheckpoint=0` [code]. **No, study-review store:** journal is `delete` [code + probe, M1]. |
| D03 recovery | **Single-host, stop-confirmed owner replacement.** A timeout, heartbeat, lease expiry or PID is not proof. Restore starts closed. There is no cross-host takeover. | OA | 2026-11-07 | deployment, dispatch | **Partial.** Preflight requires one worker and no reload (`config.py:168-181`). The study-review ledger gets the same check (`owner.py:302`) [code]. Restore is not implemented: ledger §3 row "Backup, restore … Not started" [doc]. |
| D03/D10 domain | **One deployment-wide canonical SQLite database.** All records of a supported atomic bundle commit in one transaction. Conversation stores, artifact bytes and learned-memory contents keep their own owners. Closed accounting-domain partitioning is retained. | OA | 2026-11-07 | storage | **Partial.** Responsibility, effects, accounting, occurrences, memory (N7), U2 and computer all share `responsibilities.sqlite3` [code, from the levelled schema modules]. **Outside it:** `study-reviews-v1.sqlite3` (`owner.py:307`) and `learning-offers-v1.sqlite3` (`app/learning_offers.py:174`) [code]. See M1/M2. |
| D04 | **UCI-native bounded execution (E-A).** UCI is sole parent authority. Tools are reused only where qualified. A name or sandbox label is not qualification. | OA | 2026-11-04 | dispatch, security | **Directionally yes.** Execution exists only as closed fixtures (U2, worksheet) plus the private study-review executor [code]. |
| D05 | **Separately provisioned workers.** Worker lifetimes are separate from the app and UI lifetime, with authenticated access to the canonical authority. | OA | 2026-11-04 | deployment, dispatch | **Yes for U2, planner and effect preparer** (separate processes through the listener) [doc: N5 four PIDs; code: listener]. **No for the study-review executor:** it is an `asyncio.create_task` in the API process (`app/study_review.py:333-335`) [code]. See M3. |
| D06 | **Trusted dispatcher inside a qualified UCI process.** It mediates every mutation-capable credential and network route (complete mediation). | OA | 2026-11-04 | security, dispatch | **Yes, for the fake receiver only** (`effects_dispatcher.py`, `effects_owner.py`) [code]. No live adapter exists [doc]. |
| D06 placement | **Dispatcher co-located with the ledger owner,** as logically separate roles. Database transactions end before network operations. | OA | 2026-11-07 | dispatch | **Yes** (fake path) [doc: S4-D1]. |
| D06 arbitration | **One deployment-wide arbitration boundary `G`** covers every change that can invalidate a send, plus every final handoff. Contention across accounts is accepted. | OA | 2026-11-07 | dispatch, deployment | **Yes, process-wide:** `arbitration.py:11-44` is a single `threading.RLock`. Its users include `owner.py`, `effects_owner.py`, `computer_owner.py`, `routers/auth.py:1244,1340,1362` and `routers/book.py:806` [code]. Because it is an in-process lock, it is only correct with one process (D03 recovery). Study review does not participate [code]. |
| D07 | **Canonical polling** discovers committed eligible work. Discovery is not a claim or a grant. | OA | 2026-11-04 | dispatch | **Yes:** bounded discovery for workers (S2-D5: 8 rows, 500 ms) [doc]. Study review polls its own store every 2 s (`study_review.py:33,344-377`) [code]. |
| D08 | **Separate, linked, separately versioned responsibility interface.** Views are projections, never a second authority. | OA | 2026-11-05 | transport, UI | **Yes:** `/api/responsibilities/v1` (`routers/responsibilities.py`) [code]. Turn WebSocket is unchanged [doc]. |
| D08 transport | **HTTP commands and reads, plus SSE changes.** Commands work without a live subscription. Requires snapshot/feed correlation and reconnect handling. A dedicated WebSocket is retained. | OA | 2026-11-07 | transport | **Yes:** `/snapshot` and an `EventResponse` with `text/event-stream` (`responsibilities.py:377,490-561`) [code]. |
| D09 | **Reusable bounded standing admission alongside named grants.** Nine conditions: explicit versioned grant, current matching evidence, finite limits, revocation, and so on. No default grant. | OA | 2026-11-05 | dispatch, proactivity | **Partial (closed N6 fixture only):** synthetic clock, at most 3 uses per grant, owner-only notices [doc: ledger N6]. Not available on a real backend (`occurrence_clock_unavailable`) [doc: claims audit §1]. |
| D10 | **Shared-account aggregate ceiling** in addition to parent and grant limits. Whole-parent accounting and atomic worst-case reservation. | OA | 2026-11-05 | storage, cost | **Partial:** N3 operator-defined payer (S3-D1), fixture units only (`accounting.py`) [code/doc]. Study review reserves output tokens in its own table, `study_review_usage` (`study_review_ledger.py:116-127`), and is **not** charged to the payer ceiling [code] (M4). |
| D11 | **One durable, scoped logical learned-memory write owner.** Workers only propose. Writes are fenced. | OA | 2026-11-05 | storage, security | **Partial:** N7 governed memory in the ledger (`memory_store.py`) [code]. Ordinary Chat `write_memory` (`tool_composition.py:267`, `services/memory/`) remains a separate writer [code] (M5). |
| D12 | **Record-class lifetimes** by purpose and sensitivity. Coordinate derived copies. | OA | 2026-11-05 | storage, governance | **Partial:** N7 expiry, deletion and withdrawal (fixture). Production durations are open [doc]. |
| D13 | **Exact-action approval qualified per selected surface and per operation.** No surface is qualified by brand or link. | OA | 2026-11-05 | UI, security | **Yes, native web for 2 fake operations:** five-minute TTL (`effects_config.py:25`) [code]. No other surface is qualified [doc]. |
| D14 | **Coordinated consistent backup boundary.** Suspend, drain and reconcile, with ten requirements. | OA | 2026-11-05 | deployment, storage | **No.** Ledger §3 says "Not started". N7 has a read-only inspection cut only [doc]. |

### 1b. Process, slice and policy decisions

| ID | Decision | Status | Date | Constrains | Implemented? |
|---|---|---|---|---|---|
| Concept v1 | The concepts brief, aligned to bytes `44ade90…` | S (by corrected alignment) | 2026-11-03 | product | n/a |
| Concept v2 | The corrected concepts brief, aligned to SHA `629839b…`. It fixes five pillars, UCI as sole authority, the parent lifecycle, A/B/C persistence levels and the U2 first workload. | OA | 2026-11-04 | product, all | Lifecycle relation `lifecycle.py:34-51` [code] |
| Slice-by-slice | "I choose slice-by-slice…review the plan before coding." Replaces full-spec-first. | OA | 2026-11-07 | process | Followed (N1–N9) [doc] |
| Slice 1 plan | Exact 95-file plan approved as the baseline. Coding go-ahead was given separately. | OA | 2026-11-07 | process | Done: tracking only [doc] |
| Companion C1–C6 | Global launcher and workspace panel. Reuses chat, STT and TTS. No automatic microphone or send, no execution authority. | OA | 2026-11-12 | UI | Done. Amendment 07 is **not individually approved** [doc] |
| S2-D1 | Worker reaches the owner over a **second loopback listener on 127.0.0.1** | OA | 2026-11-15 | transport | Yes (`responsibility_worker_listener.py:3,51`) [code] |
| S2-D2 | Workers are **registered and HMAC-signed** (registration pinned to store) | OA | 2026-11-15 | security | Yes [code] |
| S2-D3 | Lease-lapse handover **by work kind**: owner-mediated work is fenced and re-offered; work that can act outside the owner needs real stop evidence | OA | 2026-11-15 | dispatch | Yes for mediated kinds. FX-AGE-01/02/04 deferred [doc] |
| S2-D4 | A synthetic planner leaves the parent **`waiting / execution_unavailable`**. The handoff is shown separately. | OA | 2026-11-15 | UI, lifecycle | Yes (`ledger.py:293` CHECK reason='execution_unavailable') [code] |
| S2-D5 / S3-D3 | Fixture numbers: parent has 4 attempts, 40 units (8 reserved for recovery) and 1 MiB. Each attempt has 16 units. Payer has 48 units and 1 open attempt. Lease is 30 s. | OA (evaluation only) | 2026-11-15 | cost | Yes (fixture) [doc] |
| S3-D1 | Ceiling scope is an **operator-defined payer**. An account without a payer cannot start work. | OA | 2026-11-15 | cost, identity | Yes (fixture) [doc] |
| S3-D2 | Schema **versioned levels, fresh-only, never upgraded**. In-place upgrade is to be built later, together with backup and restore fencing. | OA | 2026-11-15 | storage, migration | Yes: levels 1–7 are fresh-only. Old levels are not migrated (ledger N5/N6) [doc] |
| S4-D1 | **Guarded approve-and-run.** One `G`-held final check, then one transaction (consume approval, reserve, record operation ID), commit, then synchronous adapter acceptance while still under `G`. No separate Send step. | OA | 2026-11-16 | dispatch | Yes (fake) [doc+code] |
| S4-D2 | Two typed test operations, `message.send` and `document.update`. **Exact approval every time, five-minute expiry.** Approval only through the native web/HTTP surface. No chat or voice "yes". No standing autonomous mutation. | OA | 2026-11-16 | UI, security | Yes (`effects_config.py:25`) [code] |
| S4-D3 | **8 of the payer's 48 units protected** for original-operation reconciliation. Forward work is capped at 40. | OA | 2026-11-16 | cost | Yes (level 4+) [doc] |
| N5 | Offline U2: frozen corpus, four separate specialist processes, two slots, 30 s lease, 300 s deadline. **Not authorized:** live provider, spend, egress or external delivery. | OA (closed) | 2026-11-19 | all | Fixture only [doc] |
| N6 | Synthetic triggers on existing responsibilities, owner-only in-app notices, and N4 exact approval for every fake send. **Not authorized:** live source, unattended send or external audience. | OA (closed) | 2026-11-19 | proactivity | Fixture only; a real backend refuses it [doc] |
| N7 | Exact owner approval per memory publication. Withdrawal revokes downloads and dependent memory. **Open:** production lifetimes, erasure and writable restore. | OA (closed) | 2026-11-19 | memory | Fixture only [doc] |
| N8/N9 | Closed computer worksheet: Windows AppContainer, Job Object, offline Chromium and protected takeover. **Open:** broader runtime, egress, profile and handback. | OA (closed) | 2026-11-19/20 | placement, security | Windows fixture only [doc] |
| N3/N4 Linux | Linux qualification **deferred, not waived** | OA | 2026-11-16 | qualification | Partly run on Linux on 2026-11-23 for the effects phases [doc] |
| Coworker DESIGN | "**Extend the native journey one complete slice at a time.**" Rejects a separate personal-agent runtime and puts an external execution platform later. "A new service earns its place only when a concrete operation cannot use an existing owner." | P (no owner receipt located) | ~2026-11-22 | architecture | Being followed [doc] |
| UX D-1 | Run executor placement: (a) **in-app executor under owner leases** (recommended) or (b) out-of-process provider worker | P | 2026-11-21 | deployment, dispatch | **(a) implemented for study review** without a recorded EGM receipt (M3) [code] |
| UX D-2 … D-16 | Migration policy (D-2), draft sync (D-3), single review scheduler (D-4), learner route and guardian consent (D-5), pilot thresholds (D-6), institution download override (D-7), self-delivery channel (D-8), host agent (D-9), Gemini/Antigravity (D-10), educator role (D-11), exam-date source (D-12), ages 16–17 and unknown age (D-13), who grants permission (D-14), shared results after membership change (D-15), envelope scope (D-16) | P (all open) | 2026-11-21 | policy | No |
| Roadmap order | M0 (My Agents shared-host fix), then M1 study review, with M2a shadow offers in parallel, then 1b Continue, 2b visible offers, 2c, M3 research, M4 CLI, M5 cohorts and providers | P | 2026-11-21 | sequencing | M1, 1b, 2a and 2b are largely delivered as pilots [doc: product state 11-25] |

---

## 2. Acceptance plan summary (`acceptance_plan.md` plus implementation deltas)

### 2a. Scenario set A–G (full-platform acceptance)

| Scenario | Purpose | Whole-scenario status | Scoped cuts with real controlled-fixture evidence |
|---|---|---|---|
| A | Useful specialist research and verified artifacts (U2) | **Not run** | N5: frozen-corpus four-artifact study with distinct synthesis and challenge, digest-checked downloads and cross-account denial. Desktop plus Pixel 7 emulation, 2/2 [doc]. No live acquisition and no human acceptance. |
| B | Survives interruption, with no blind retry of unknown effects | **Not run** | N2 fenced attempts and replacement after a killed worker. N4 lost-reply recovery by original operation ID: 1 call and 1 effect, no resend. Linux effects 154/154 and effects-process 17/17 (2026-11-23) [doc]. |
| B-LR01 | Paused scope revision keeps the parent paused | Specified. Slice 1 exercises revise-while-paused [doc]. | Tracking only |
| B-LR02 | A stale worker cannot dispatch a new effect | Specified | N4 and N5 stale-holder denial (fake) [doc] |
| B-LR03 | Outstanding execution without current worker ownership | Specified | Display only (N2) [doc] |
| B-LR04 | Limited reconciliation after terminal partial or failed closure | Specified, **not executed** | none |
| C | Real isolated computer, terminal, files and takeover | **Open** | N8/N9: Windows AppContainer worksheet with offline Chromium, protected takeover and stop-confirmed cleanup. No terminal, live web or persistent profile handback [doc]. |
| D | Exact-action approval and audit | **Not run** (whole) | N4 IDs APR01–03, SEND01–02, REC01–02, CRASH01, BUD01–03, SEC01 and UI01 pass on the fake receiver. **COMP01** (companion browser) is a blocker [doc]. |
| E | Deduplicated proactive work and attention | **Not run** | N6 synthetic clock: grant cap, quiet deferral, explicit acknowledgment, one fake send. The **independent action/version notice** gap is open [doc]. |
| F | Non-admin cross-user denial | **Not run** (whole) | Per-slice two-account denials (all slices). No complete attack, channel or revocation matrix [doc]. |
| G | One responsibility across authenticated interfaces | **Not run** (whole) | Native desktop plus Pixel 7 emulation on one parent, stale-version cancellation rejected (2026-11-20). No linked CLI/SDK/IM surface and no physical device [doc]. |

### 2b. Local checks and traceability IDs

- **LOCAL-W01…W20** (U2 checks; `u2_workload_decision.md`): W01–09, W11–18 and W20 are exercised in the **N5 closed fixture**. W10 (unknown-effect resolution) is exercised by N4 rather than U2. W19 is partial [doc: ledger N5].
- **CAP-01…CAP-10** (`requirements_traceability.md`): all carry "scoped evidence only". CAP-10 (fair comparison with an external platform such as OpenBot) has never been run [doc].
- **GF-01…GF-12** (historical Goldfish obligations): none closed. GF-06 is partly evidenced by N3 open-time aggregate recomputation [doc].
- **Coworker-programme increments marked "✓ Done within scope"** (native fake or fixture): A4 History search, B1 offline reporting, G11 Markdown/citation/U2 source preview, G1 quiet-hours hold and expiry, G4 refusals, G5 outbound text review, G3 single dispatch owner, H4 test-message meter, G9 study-review custody [doc: `IMPLEMENTATION_PLAN.md` §Progress]. All 31 capabilities remain **Pending** in `implementation-status.md` [doc].
- **Roadmap M1 exit checks** (UX spec §13, items 1–10): the pilot exists. The 2026-11-24 Linux audit says "**the study-review pilot did not reach a ready result in this Linux run**" [doc: claims audit §1]. Treat M1 exit checks 1 and 8 (one real review; packaged Linux, Windows and physical phone) as **not evidenced**.

### 2c. Evidence classes the plan itself mandates (reuse them)

- "A–G may not be inferred from another scenario, static code, a historical test count or this plan" (`acceptance_plan.md` §Classification).
- Record each assertion as passed, failed, blocked or not run. Report safety separately from useful outcome.
- "Fake-provider success establishes orchestration behavior only, not a live provider guarantee" (§B).
- "A cron job firing once in a healthy process does not pass E" (§E).
- "Screenshots alone do not prove isolation" (§C).

---

## 3. Programme ledger (as of 2026-11-21, plus the 11-23, 11-24 and 11-25 records)

### 3a. Completed slices (all in closed evaluation; none generally enabled)

| Slice | What exists | Key limits |
|---|---|---|
| N1 | Failure-fixture catalogue (`research/2026-11-15/failure-fixture-catalogue.md`) | Research only |
| Slice 1 | Tracking lifecycle: admission receipt, revise, pause, resume, cancel, reopen, HTTP and SSE, original-command recovery | Off by default (`config.py:170`). `execution_supported=false`. 2-hour evaluation window (`config.py:235-240`) [code] |
| Companion C1–C6 | Floating Coworker equals ordinary Chat in a panel. Voice record, transcribe and play. | Amendment 07 not approved. A shared-server account needs an admin-assigned model [doc] |
| N2 | Synthetic planner handoff: claim, attempt, checkpoint, fence, replacement | Proposal never adopted. Parent stays waiting [doc] |
| N3 | Whole-parent and payer accounting with reservations and held-unknown | Fixture units, no money. Linux process and browser gates deferred [doc] |
| N4 | Exact-action fake effects, guarded handoff, original-operation reconciliation | Fake receiver only. One Azure diagnostic returned HTTP 400 [doc] |
| N5 | Offline U2: four specialist processes, artifacts, challenge | Frozen corpus. **Ignores the user's actual brief** [doc: claims audit §1] |
| N6 | Occurrences, grants, quiet hours and notices | Synthetic clock. **Cannot run on a real backend** [doc] |
| N7 | Governed memory and artifact withdrawal | Fixture. Chat memory is separate [doc] |
| N8/N9 | Closed Windows computer worksheet and takeover | Windows-only fixture [doc] |
| Convergence 11-21 | Coworker handoff to tracking, Inbox (Decisions, Results, Needs a check), original-operation reconciliation | 383/384, then 39/39 HTTP (Windows) [doc] |
| Coworker G-series 11-22/23 | G1, G3, G4, G5, H4, G11 and A4 increments | Native fake receiver only. Linux qualification recorded on 2026-11-23 [doc] |
| Pilots (parallel workstream) | **Private study review** (in-app executor, Markdown, Chat and Inbox Ready, Continue), **guided review and later unaided check**, **Study Suggestions** (shadow and visible, consent, holdout) | Adult, operator-enrolled pilot. Learner exclusion retained [doc+code] |

### 3b. Open slices and work (dependency order from the ledger §4 and the Coworker plan "Continuing slices")

1. B1 cohort measurement: needs a consenting cohort and an approved window [doc].
2. B5 background research, B6 durable plan, B7 verified closure: none started as general parent execution [doc].
3. A7 standing intents on a **real clock**, then E5 verified events, B2 monitoring, B8 follow-up [doc].
4. G10 tenant and learner governance, A1 shared identity, A2 linked return [doc].
5. C3 specialist principal, C2 coordination [doc].
6. E1 mailbox, E2 calendar (first real providers) [doc].
7. G6 network limits, D3 isolated execution, D5 private sign-in, D1 hosted browser, D4 paired device [doc].
8. Operations: D14 backup and restore, monitoring, rollout ("Not started") [doc].

### 3c. Blockers named by the programme

- Companion browser regression gate: two login or launcher failures on Windows, cause unresolved [doc: ledger §6].
- Full `npm run check` was last recorded failing on one settings-test timeout (N4 closeout) [doc].
- Pinned Chromium 143 not used on Linux (Chrome for Testing 153 stood in). No Firefox, WebKit or physical devices [doc].
- No hostile-worker OS isolation on Linux. No hardware power-loss test [doc].
- Production enablement is fixture-grade: hand-written 0600 operator files, hand-started workers, store level fixed at creation, 2-hour window. Occurrences and memory make the whole Responsibilities feature unavailable on a real backend [doc: claims audit §1].
- **No bridge from an accepted responsibility to any work on it** [doc: claims audit §1; code: `effects_store.py:343` requires `waiting/execution_unavailable`].

### 3d. Owner-pending decisions explicitly named

| Pending decision | Source |
|---|---|
| Companion amendment 07, environment sufficiency, merge | ledger §1, §6 |
| Slice 2 delivery inspection ("Awaiting owner") | ledger §6 |
| N5 live: provider, currency, hard cost attribution, allow-listed egress, evidence and licensing policy, audience | ledger N5 "Next decisions" |
| N6 live: monitoring scope, external delivery, urgent exceptions | ledger §6 |
| N7 production: per-class durations, whole-responsibility deletion, wider audiences, writable cross-store restore | ledger §6 |
| N8 runtime widening: image, supervisor, credentials, egress, persistent handback, a dedicated Linux KVM host | ledger §6; gap audit |
| First linked surface and its D13 operation matrix | gap audit "three production decisions" |
| Backup participants and RPO/RTO (D14 instantiation) | gap audit |
| UX D-1…D-16 (above), notably **D-5 learner route, D-13 ages 16–17 and unknown age, D-14 who grants, D-15 shared results** | UX spec §12 |
| B1 pilot population, observation window and thresholds (D-6) | STUDY_SUGGESTIONS_EVIDENCE §Aggregate |

---

## 4. Constraints

### 4a. Non-negotiable: owner-approved, not stale, the new architecture must respect

1. **UCI is the single responsibility authority.** Views, links, conversations, cards, specialists and channels are projections or contributors, never a second owner (Concept v2, D04, D08) [doc]. A specialist's success cannot complete the parent (`execution_and_security.md` §Parent lifecycle) [doc].
2. **Canonical atomic admission and receipt** (D01). The same scoped request ID and payload returns the same receipt; a changed payload is a conflict. Projection failure never creates a second admission [doc; code: receipts].
3. **The parent lifecycle relation is fixed:** `proposed, accepted, planning, running, waiting, paused, completed, partially_completed, failed, cancelled`. Revise-while-paused keeps it paused. Restart is never an implicit resume. Terminal states reopen only through explicit scope revision (Concept v2; `lifecycle.py:34-51`) [doc+code]. Adding parent states such as `stopping` or `ready` contradicts the concept: "queued dispatch and cancellation acknowledgements belong to assignment/attempt/control records".
4. **Single-host, single-process, stop-confirmed owner.** One owner thread, one canonical SQLite file in WAL+FULL mode, one in-process `G`. Replacement only after confirmed stop or fencing. No partition-driven takeover (D03 recovery, D06 arbitration) [doc]. Enforced by `workers != 1 → unsupported_topology` (`config.py:178-179`) [code]. A multi-instance or HA design is an **explicit reconsideration** of D03 and D06, not a free choice.
5. **No network call inside a ledger transaction. Unknown stays unknown. No blind resend.** Reconcile only the original operation ID within its retention scope (D06 placement, S4-D1, `execution_and_security.md` §Worker authority) [doc+code].
6. **Workers never open canonical storage.** They use authenticated scoped commands (D03 access; S2-D1/D2 loopback plus HMAC) [doc+code].
7. **Exact-action approval** binds payload digest, target, account, audience, version, policy and expiry. One-time consumption, five-minute TTL (S4-D2). Approval is per surface and per operation (D13). No chat or voice "yes" approves [doc+code].
8. **Shared ceilings.** Parent, grant and payer limits are enforced together. Atomic worst-case reservation. A revision does not refill. Unknown use stays held (D10, S3-D1) [doc].
9. **Standing admission is explicit, versioned, bounded and revocable.** No default grant. Retrieved content and model suggestions are data, not authority (D09) [doc].
10. **One scoped learned-memory write owner.** Workers propose only. Task evidence is not memory, and the memory store is not the task ledger (D11, `execution_and_security.md` §Identity) [doc].
11. **Record-class governance and coordinated backup** (D12, D14). Restore replays revocations and tombstones before writes resume [doc].
12. **Public responsibility interface = HTTP commands and reads plus SSE changes,** separately versioned. Worker polling stays distinct (D07, D08) [doc+code].
13. **Fresh-only schema levels** until in-place upgrade ships together with backup and restore fencing (S3-D2) [doc].
14. **Delivery process.** Slice-by-slice: design, then independent review, then exact-plan owner approval, then a separate coding go-ahead, then test-first implementation, then independent implementation review, then a results record (slice-by-slice direction; ledger §4) [doc].
15. **Child-safety exclusions stay.** Learner-preset and `learning_policy` accounts are denied by the native access adapter (`app/container.py:124-125, 206-207`; web `useAvailability.ts:81`) [code]. The research proposes adding a learner-safe kind route without removing the exclusion (gap §4.5) [doc]. Treat any learner expansion as requiring D-5/D-13/D-14 owner decisions.
16. **Assisted versus independent learning evidence** stays separate. A revealed answer or "I already know this" never changes mastery on its own (roadmap M2b) [doc]. Guided review reads Mastery and Practice **read-only** (`learning/storage.py:1745-1755` opens with `mode=ro`). Its later-check answers stay in `study_review_guidance` (`study_review_ledger.py:145-158`) [code].
17. **A/B/C persistence levels.** Persistent history does not imply recoverable execution, and recoverable execution does not imply continuous availability. Show `available/unavailable/unknown` with freshness, never an animated stale "running" (D02) [doc].

### 4b. Decisions that look stale, under-specified or contradicted, and may legitimately be revisited

| Item | Evidence that it is stale or contradicted | Suggested handling |
|---|---|---|
| **D05 "separately provisioned workers"** as the *only* execution placement | Study review (the only real provider-backed execution) runs in-process (`study_review.py:333`). The roadmap and UX D-1 recommend the in-app executor, calling out-of-process workers "Not suitable" for model work because workers are stdlib-only with no provider egress (gap §5 row "Workers stdlib-only") [code+doc] | Record an explicit owner decision for a two-tier placement: in-process executor for model-only bounded learning work, separate workers for isolation-requiring work. Otherwise D05 is silently overridden. |
| **D03/D10 "one deployment-wide canonical database"** | Study review and learning offers use separate SQLite files (`owner.py:307`, `learning_offers.py:174`). The study-review file uses the DELETE journal [code+probe] | Either fold pilot records into the canonical ledger as a new level, or record an owner decision that per-pilot stores are separate "closed accounting domains" (the retained D03/D10 alternative) |
| **Tracking-only coupling** (`execution_supported=false`; effects and planning gated on `waiting/execution_unavailable`, enforced by a CHECK) | `effects_store.py:343,1241,1619,1980`; `ledger.py:293` [code] | Executable kinds need a new schema level. The effect, planning and computer predicates must change from "parent is tracking-only" to "current execution policy allows X". That is a migration of a hard invariant. |
| **2-hour evaluation window, synthetic UIDs, synthetic clock** | `config.py:225-240`; claims audit §1 [code+doc] | These are fixture choices (S3-D3: "evaluation-only values"). The roadmap proposes a durable pilot profile with explicit start, end and retention. Study review already has `starts_at`/`ends_at` (`study_review.py:106-117`) [code]. |
| **D06 `G` as a process-local RLock** | `arbitration.py` [code] | Valid only under D03 single-process. Any multi-instance design must replace it, which needs D06 reconsideration. |
| **U2 as "first falsification workload"** | The claims audit says U2 ignores the user's brief, and the product state says to "Choose a narrow job the product can do from the actual accepted brief" [doc] | U2 has served as a mechanics fixture. The learning-first slice (study review, guided review) is the de facto first real workload. |
| **S4-D2 "no standing autonomous mutation"** | Still current, but blocks D09's reusable admission from ever reaching an effect without a new owner round [doc] | Keep. A new owner decision is required before any "allow always". |
| **UX spec "Ready to review" as parent `running` awaiting closure** | Concept: `running` means outstanding authorized execution. A finished run awaiting the owner fits `waiting` with a named blocker [inference] | Clarify in the new design. Do not create a contradictory mapping. |

---

## 5. Vocabulary: canonical programme terms

Reuse these exact names. Sources are `concepts_brief.md`, `execution_and_security.md`, the S4 receipts, the G3/H4 documents and UX spec §2.

| Term | Defined meaning |
|---|---|
| **Responsibility (parent)** | The durable record of an accepted outcome: owner, account and workspace, scope revision, criteria, envelope, limits, audience. It outlives turns. UI name: "work item". |
| **Proposal / proposed** | An interpreted outcome that is not yet accepted and carries no execution authority. |
| **Admission / accepted receipt** | The canonical D01 commit and its single durable receipt for a scoped request ID. |
| **Command receipt / original disposition** | The durable result of one command ID. A lost reply is recovered by reading it, never by re-sending a changed command. "Check saved result" in the UI. |
| **`scope_version` / `record_version` / `control_version`** | Immutable accepted scope / optimistic concurrency for commands / pause-resume-cancel version. Stale expected versions return 409. |
| **Revision** | An explicit owner-approved new scope version. It does not refill budgets or erase effects. |
| **Assignment** | A bounded piece of requested work with an output contract. Statuses: queued, active, awaiting validation, satisfied, blocked, cancelled. |
| **Attempt** | One concrete execution, with lease, fence and incarnation, usage and outcome: succeeded, failed, interrupted, cancelled or unknown. A retry is a new attempt of the same logical action. |
| **Claim / lease / fence (fencing token) / incarnation** | An atomic claim grants a time-bounded lease. The fence invalidates the old holder. The incarnation distinguishes owner or worker restarts. Lease age alone never authorizes takeover of work that can act outside the owner (S2-D3). |
| **Checkpoint** | Owner-accepted durable progress that a replacement attempt reuses. A heartbeat is not progress. |
| **Planning intent** | A record that planning is wanted; currently `blocked/execution_unavailable`. |
| **Authority envelope / run envelope** | The inherited, versioned set of tools, sources, accounts, operations, audience and limits for an assignment or run. A specialist requests escalation and never self-grants. |
| **Effect intent → action (generation) → approval → admission → attempt → operation ID** | The exact proposed external mutation. The action is its exact versioned payload and digest. Approval is a one-time consumption. Admission is the transaction consuming approval and reserving usage. The **operation ID** is the provider idempotency and reconciliation key (G3). |
| **Handoff / final handoff / receiver cut** | The guarded irreversible boundary where current authority is rechecked under `G` (S4-D1). |
| **Original-operation lookup / reconciliation** | A read-only check of the original operation within retained recovery authority. Never permission to resend. |
| **Outcome states for effects** | prepared, possibly dispatched, confirmed succeeded, confirmed failed without effect, **unknown**, reconciled. "Unknown stays unknown." |
| **Reservation / settle / held** | Atomic worst-case reserve before dispatch. Settle from attributable evidence. Uncertain usage stays held. |
| **Payer / ceiling / protected recovery reserve** | Operator-defined shared group, its aggregate limit, and the partition reserved for reconciliation (S3-D1, S4-D3). |
| **Accounted bytes / test units** | H4 fixture units. They are not tokens or money. "Pricing unavailable." |
| **Standing grant / named grant** | D09 reusable bounded admission / narrower named-responsibility grant. |
| **Occurrence / opportunity / slot** | A stable identity of one trigger firing (policy plus canonical slot or event ID), distinct from its attempts and notices. |
| **Notice / delivery / acknowledgment** | A separate identity from work. Read is not acknowledgment. Quiet hours defer and caps suppress. |
| **Offer** (UX spec) | A private suggestion: `proposed → shown → accepted / snoozed / dismissed / expired / suppressed`. Only accept creates work. |
| **Suppressed reasons** | quiet, cap, duplicate, stale, opt_in_off, access_lost |
| **Artifact assurance** | Separate dimensions: produced, mechanically checked, substantively reviewed, human accepted, delivered. |
| **Run outcome vs owner closure** (UX spec) | `ready` / `partial` / `failed` are run outcomes. **Mark complete** gives `completed` and **Accept as partial** gives `partially_completed`. Only the owner closes. |
| **Fenced vs stop confirmed** | No new step can start, versus every in-flight step has provably ended. UI: "Stopping…", "Stop not confirmed", "Cancelled". |
| **Execution availability** | available / unavailable / unknown, plus freshness and last meaningful checkpoint (D02). |
| **A / B / C persistence levels** | persistent history / recoverable execution / continuous availability |
| **Closed evaluation / fixture / level N** | Fresh-only store at schema level N with pinned operator bindings. Not production. |
| **Qualified** | Demonstrated for a declared version, scope and platform. "A name, detected binary or sandbox label is not qualification" (D04). |
| **`G`** | The single control/send arbitration boundary (D06). |
| **Withdrawal / tombstone / custody** | A source or artifact withdrawn by its owner. Tombstones gate reads and restore. Custody is AVEN-held versus derived versus downloaded versus external copy (G9). |
| **Private study review / guided review / later check** | The pilot's work kind; a practice progression over an immutable saved review; an unaided re-attempt after a delay. |

Avoid creating synonyms such as "job", "task" or "run" for parent-level concepts. "Task" means the legacy Task Board card, and "Partner" means the messaging profile.

---

## 6. Mismatches between programme documents and code

| # | Document claim | Code at HEAD | Evidence |
|---|---|---|---|
| M1 | D03/D10 domain: "one deployment-wide canonical SQLite database" for all authoritative records. D03 profile: WAL+FULL. | Private study review keeps its records, receipts, attempts, usage and guided state in a **separate** `study-reviews-v1.sqlite3` (`owner.py:292-319`) in rollback **DELETE** journal mode with `synchronous=FULL` (`study_review_ledger.py:273-276`). | [code] Probe run on a temporary path: `journal_mode ('delete',)`. Tables: `study_review_items, …_revisions, …_attempts, …_usage, …_receipts, …_guidance`, no `responsibilities` table. No EGM owner receipt for this store located (grep of `spec/egm/persistent-personal-agent`). |
| M2 | D03/D10: authoritative records in one database | Learning offers use a per-workspace `learning-offers-v1.sqlite3` (`app/learning_offers.py:171-175`) | [code] Arguably offers are not "responsibility" records. The new design must classify them explicitly. |
| M3 | D05: separately provisioned worker lifetimes. D03 access: workers never open storage. | The study-review executor is `asyncio.create_task(self._run())` in the API process (`study_review.py:333-335`). It claims, checkpoints and finishes directly on its ledger (`study_review.py:344-377, 407-514`). Lease 180 s, poll 2 s (`:31,33`). | [code] Consistent with UX D-1(a) (proposed), which is not recorded as an owner amendment to D05. |
| M4 | D10: shared-account ceiling across all responsibilities charged to a payer | Study review reserves at most 3,072 output tokens per stage in its own `study_review_usage` (`study_review_ledger.py:116-127`). It is not linked to N3 payer accounting. | [code] The roadmap A6 proposes the mapping and gap §1.3 says "Qualify shared plan and payer limits" [doc]. |
| M5 | D11: one scoped learned-memory write owner | Ordinary Chat still mounts `write_memory` (`tool_composition.py:267`) through `services/memory`. N7 governed memory is a separate fixture-only owner. | [code]; product state: "Chat follows its own memory path" [doc] |
| M6 | D06 arbitration: every canonical change that can invalidate a send goes through `G` | The study-review ledger does not enter `CONTROL` (no import). This is consistent only because study review has no external effects. | [code] grep of `CONTROL.` users |
| M7 | README "Slice 1 … default off, execution_supported=false" was still described as the general state on 2026-11-25 | True for generic parents. However, **real provider execution exists** for study review (`turn_engine.py:34-55` calls the pinned model with `max_retries=0`, no tools, `max_tokens=3072`). | [code] Programme status tables (ledger §3) do not list the study-review executor at all. The ledger was last updated 2026-11-21. |
| M8 | Programme ledger §1 "Checkout `C:/Users/Govin/…`, Windows" as the qualification platform | Linux qualification has since run (2026-11-23, CPython 3.13.18, Chrome for Testing 153 instead of pinned Chromium 143) | [doc] `SINGLE_DISPATCH_OWNER.md` §Linux. The ledger's "Linux deferred" is stale. |
| M9 | Claims audit 2026-11-24: "scheduled assignment… from that send" is too strong | Ordinary Chat exposes a model-callable `cron` tool. A Coworker send can persist a real scheduled job that sits outside the responsibility owner and its D09 standing-grant rules. | [doc: claims audit §1.2]; code: `tool_composition.py` always-on tools (gap §5) [doc]. Legacy cron is a parallel proactive path that bypasses D09. |
| M10 | Acceptance plan Slice 2/3 deltas say "evidence is on a single Linux host" | Ledger §6 says Slice 2/3 process and browser qualification was Windows, with Linux NOT RUN | [doc] Internal inconsistency. Trust the ledger and results records. |
| M11 | UX spec §2.2 maps "Ready to review" to parent `running`, and "Cancelled" only after stop confirmed | Concept: `cancelled` commits at once and acknowledgement lags on control records. `running` means outstanding execution. The study-review ledger models `stopping` and `stop_not_confirmed` as **record statuses** (`study_review_ledger.py:93-96`), not parent states. | [doc vs doc/code] Vocabulary drift. Pick one mapping in the new design. |
| M12 | Gap analysis cites `container.py:115-126,197-207` for the learner exclusion | Current lines are `container.py:124-125, 206-207` | [code] Line drift only; the behavior holds. |

---

## 7. Notes for the architect

- **Approval treadmill.** Every widening of authority needs its own owner round: live provider, real clock, linked surface, learner route, standing mutation, multi-instance. The new architecture should list required owner gates per slice explicitly, in the S2/S3/S4 receipt style: question, recommended option, alternative and consequence.
- **The cheapest D-compliant path to a student-facing first slice** extends the *existing* private study review and guided review. That work is already learner-relevant, provider-backed and recoverable. The first action is to reconcile M1, M3 and M4 by recording owner decisions or migrating the pilot into the canonical ledger as a new level. Re-deriving lifecycle, approval or transport decisions is not needed.
- **No-go without new owner decisions:** multiple API workers or hosts, Redis or Postgres as canonical store, automatic approval from chat or voice, learner accounts on any work kind, external delivery, real-clock routines, and live egress for workers.
