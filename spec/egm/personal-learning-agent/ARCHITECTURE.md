# AVEN personal learning agent: target architecture and delivery programme

| Field | Value |
| --- | --- |
| Status | **Reviewed draft — awaiting owner approval.** Not final until a human owner approves it. Nothing here authorizes implementation. |
| Handoff commit | `d5c45ac9847825fe6f66d95a0bcca4561b3591bd` (`work`), which introduced `research/research/aven/personal-agent-architecture-claude-handoff.md` |
| Code revision analysed | `d5c45ac`, whose code is byte-identical to `b63d235e9a123eac245c2dc1d472c529c7dd600f`. Later commits up to `06cadbd` add research documents only. |
| Audit base | `e796dd104a07920a41fd212573d62e6f6730cd59` (`research/research/aven/backend-architecture-current-state-2026-11-25.md`) |
| Date | 2026-11-25 |
| Sibling documents | [FIRST_SLICE.md](./FIRST_SLICE.md) (full first-slice plan), [EVIDENCE_MATRIX.md](./EVIDENCE_MATRIX.md) (merged study matrix; rows E1–E24 from R1 and F1–F24 from R2), [BRANCH_RECONCILIATION.md](./BRANCH_RECONCILIATION.md) (audit vs branch vs pilot vs closed evaluation), research inputs [R1](./research/R1-studies-aionui-opendots-openduet.md), [R2](./research/R2-studies-openfuse-superbot.md), [R3](./research/R3-runtime-reconstruction.md), [R4](./research/R4-learning-evidence-path.md), [R5](./research/R5-coworker-work-path-and-reconciliation.md), [R6](./research/R6-prior-programme-decisions.md), [R7](./research/R7-completeness-critic.md), [R8](./research/R8-gap-fill.md) |

---

## 0. Opening: where AVEN stands, what governs the design, and what to build first

### 0.1 Verified current capabilities

Evidence levels follow the programme convention. **L1** means a frontend affordance exists. **L2** means a controlled receiver, fixture model, synthetic clock or fake provider passes. **L3** means a live capability works in a deployed topology. Evidence tags are defined in §1.2.

| Capability at `d5c45ac` | Level | What the evidence actually shows |
| --- | --- | --- |
| Attended tutoring (Chat, Mastery, Practice, Reading, Courses) | L3 by deployment, not re-qualified here | Ordinary product paths. Chat turns have durable identity, fenced terminal writes and event replay. A lost coroutine, including one parked on `ask_user`, is failed `worker_lost` and must be regenerated (`services/session/turns/executor.py:181-206`; `runtime/coordination/recovery.py:45-100`) [code] [test-run R5, R8]. |
| Study Suggestions (offer pilot) | L2, live-capable | Local scan of native Mastery and Practice due state every 60 s with no model. Consent, quiet window, daily cap, shadow, visible and holdout phases, and correction controls (`app/learning_offers.py:198-248`; `services/learning_offer_store.py:67-104, 385-497`). 24 tests passed [test-run R5]. It runs in every API worker; it does **not** require one worker (R7 §2.2 correction). No consented cohort data exists. |
| Private study review | L2; L3 only per a doc-only Windows run | Separate ledger `study-reviews-v1.sqlite3` with fenced attempts, stage checkpoints, per-stage token reservation and command receipts, driven by an in-process asyncio executor (`app/study_review.py:344-377, 407-514`; `services/responsibility/study_review_ledger.py:669-963`). 225 tests passed [test-run R5]. The Linux live run was inconclusive (`stop_not_confirmed`) [doc: claims audit 6.2]. |
| Guided review and the later check | L2 | Practice on saved generated questions, `help`/`reveal` recorded, a check scheduled 12 h after the last comparison, stored only in `study_review_guidance` (`study_review_guidance.py:10-144`; `study_review_ledger.py:572-631`) [code] [test-run R5]. The check is **ungraded**, **not unaided by construction** (its question and answer are visible on the result page and in the download), **never reaches Mastery or Practice**, has **no due-time notice**, and is deleted at review expiry (R4 §4, R7 V2–V3). |
| Continue re-entry | L2 | Exact revision re-entry, guided due checks first, cues hidden (`api/routers/continue_targets.py:170-243, 324`) [test-run R8: 6 passed]. Returns 404 with auth disabled or a device credential (`:76-79`). |
| Responsibility parent (tracking) | L2, evaluation window only | Admission receipts, pause, resume, revise, cancel, HTTP plus SSE (`api/routers/responsibilities.py`). `execution_supported` is the literal `False`; every admission ends `waiting / execution_unavailable` (`services/responsibility/models.py:116, 195-202`; `lifecycle.py:143-182`). A fixed 2 h evaluation window and `synthetic_uids` (`config.py:204-262`). |
| Exact effects, accounting, U2, occurrences, governed memory | L2 fixture only | Fake receiver with two operations (`fake_effect_receiver.py:1-7`); fixture units, no tokens or money (`accounting.py`). Occurrences and governed memory **cannot open on the product server** because the container never passes an occurrence clock (`owner.py:405-406`) [code, R7 V7]. |
| Computer worksheet and takeover | L2, Windows only | Server-side `owner_control` state (`computer_store.py:317-333`). Linux NOT RUN (`computer_runtime.py:17-19`) [doc + code]. |
| Coworker panel | L1–L3 | A floating panel over ordinary Chat. Its "Scheduled task saved" notice reports a legacy cron job that sits outside every responsibility rule (`CompanionConversation.tsx:272-279`; `tools/cron_tool.py:75-110`) [code]. Legacy cron re-arms a job cancelled during its run (`services/cron/service.py:274-286, 367-403`) [synthetic-run R3 V4, R5 §2b]. |
| Student eligibility | — | Every durable-work path denies `preset == "learner"` and any `learning_policy` (`app/container.py:124-125, 206-207`) [code, R7 V1]. Students also cannot run the Mastery tutoring capability, because `mastery_path` is not in `LEARNING_CAPABILITIES` (`multi_user/grants.py:23-26`) [code]. |

Every pilot and evaluation path needs native auth without PocketBase, one non-reloading backend worker for the review ledger and the owner, CPython with SQLite ≥ 3.51.3, and qualified local storage (R5 §2f). That is the only deployment profile this document plans for until an owner reopens D03 and D06 (§16, OD-16).

### 0.2 Governing design choices

1. **Extend the native owners; add no second runtime.** The recommended design (Design A, §4) keeps UCI as the single responsibility authority (R6 §4a-1). The personal agent is a set of typed *work kinds* admitted by existing owners. It is not a new service, account or process.
2. **Four authorities stay separate.** Native learning owners (Mastery, Practice, Reading) are the only writers of settled assessment. Work owners (the study-review ledger now, the responsibility owner after the fold in S2) own admission, attempts, receipts and results. The offer store owns suggestions and their dispositions. One memory owner (D11) owns learned statements about the learner. Work crosses into an evidence owner only through that owner's API, with explicit origin, aid and exposure.
3. **Durable work is checkpointed stages and fenced attempts, never a parked coroutine.** A chat turn is an attended interaction and is never the container for unattended work (R5 §2a).
4. **Proactivity is local and deterministic first.** A model is consumed only after an explicit accept or inside an approved standing request. Notice timing is separate from learning due-ness: a quiet window defers a notice but never moves a due date (R1 C2).
5. **Placement is tiered and explicit.** Model-only bounded learning work runs in an owner-hosted in-process executor. Anything that needs tools, egress, a browser or a desktop runs in a separately provisioned, enrolled worker. This is an amendment to D05 and needs owner approval (OD-2).
6. **The harness contract is separate from scheduling and authorization.** A harness adapter declares its capabilities. A missing capability produces a typed refusal and attended-only use, never a silent downgrade (F17, R2 §6).
7. **Exact effects go only through the effects owner and the trusted dispatcher.** Approval is per surface, per operation and per action, with a five-minute expiry (R6 §4a-7). A reviewable action names the principal who may authorize it, which for a minor or a class audience is not the learner (R2 C2).
8. **Evidence levels gate every phase.** A phase opens only on observed L2 or L3 evidence for that phase's claims. A frontend affordance never counts as a capability.

### 0.3 The first change worth delivering

**Slice S1, "Verified later check".** For an adult pilot member who accepts a Practice-sourced Study Suggestion and works through guided review, AVEN turns the delayed check into a native Practice re-attempt of the pinned question. The Practice owner grades it and records it with origin, aid and exposure provenance. An outcome link ties it back to the offer and the review. An in-app due notice that respects the learner's quiet window replaces "due is computed on read". Reviews that are not bound to a native item keep a private check, but the held-back question disappears from the result and the download until the check is submitted, and the check records a self-assessment. S1 also renews the study-review lease, which fixes the 180 s lease that is never renewed (R5 G4). It adds no student access, external delivery, new parent state or model call. §17 compares it with three alternatives, and [FIRST_SLICE.md](./FIRST_SLICE.md) carries the full plan. The student barrier it prepares for is the blanket learner deny in the native access adapter (§17.4).

---

## 1. Scope, sources and vocabulary

### 1.1 What this document decides

This document is the primary architecture proposal. It recommends one target design and the minimum durable boundaries that design needs now. It covers all eight handoff domains (§5–§12), the required maps and tables (§2, §13–§15), migration (§15), owner decisions (§16) and the slice programme (§17). It does not re-research what R1–R8 settled. Where research files conflict, R7's notes and the code at `d5c45ac` decide. Two R7 corrections apply throughout. Tests do run in this environment (R5 ran 847 pytest and 622 vitest cases; R8 ran 117 more), so earlier [test-exists] tags in R1–R4 and R6 are superseded where R5 or R8 ran the test. Study Suggestions does not require one worker.

### 1.2 Evidence tags

| Tag | Meaning |
| --- | --- |
| [code] | Read in source at `d5c45ac`. |
| [test-run] | Run and observed; the research file that ran it is named. |
| [synthetic-run] | An isolated scratch script exercised a real module (R3, R4, R5, R8). |
| [test-exists] | A test exists but was not run. |
| [doc] | Stated only in a programme or research document. |
| [study-source] / [study-screenshot] | From the comparative studies. R1 and R2 mark which claims were checked against the pinned upstream source. |
| [inference] | Reasoned from code, not executed. |
| [decision] | A design choice of this proposal. Where it touches an owner-approved constraint, it appears in §16. |

### 1.3 Vocabulary

This document reuses the canonical programme terms of R6 §5 without redefinition: responsibility (parent), proposal, admission, accepted receipt, command receipt, original disposition, `scope_version`, `record_version`, `control_version`, revision, assignment, attempt, claim, lease, fence, incarnation, checkpoint, planning intent, authority envelope, effect intent, action, approval, operation ID, handoff, original-operation lookup, reconciliation, reservation, settle, held, payer, ceiling, standing grant, named grant, occurrence, notice, delivery, acknowledgment, offer, suppressed reasons, artifact assurance, run outcome versus owner closure, fenced versus stop confirmed, execution availability, A/B/C persistence levels, closed evaluation, qualified, `G`, withdrawal, tombstone, custody, private study review, guided review and later check. "Task" still means the Task Board card, and "Partner" still means the messaging profile.

New terms, each defined once:

| Term | Definition |
| --- | --- |
| **Learner view** | The scoped, on-demand projection of a learner's typed source references for one account, workspace and purpose. It is never stored as a document. Work pins only its digest. |
| **Source reference** | A typed pointer `(owner, kind, id, revision, category, observed_at, availability)` to a native record (§5.3). |
| **Evidence category** | One of `fact`, `self_report`, `assignment`, `activity`, `settled_assessment`, `inference`, `model_summary`. It extends R4's F/I/A/S/M split with self-report and assignment. |
| **Work kind** | A typed class of bounded execution an owner can admit, for example `private_study_review`. A work kind fixes its output contract, its executor tier, its tool authority and its native-owner bindings. |
| **Executor tier** | Where a work kind's attempts run: `owner_hosted` (inside the owner process, model-only) or `separate_worker` (its own process, local or enrolled remote). |
| **Placement class** | One of P0–P6 in §9.1: the concrete host for a separate worker or a session. |
| **Native check** | A later check whose item and grade belong to a native learning owner. In S1 that owner is Practice. |
| **Private check** | The existing guided check: a generated question whose answer stays in `study_review_guidance`. |
| **Native operation** | A write to a native AVEN owner on behalf of work, keyed by a deterministic operation ID. It is distinct from an effect operation, which reaches an external provider. |
| **Outcome link** | A record joining an intervention (offer, review, check) to the native owner's record of the learner's later attempt. |
| **Exposure** | What reference material the learner saw before an attempt, and when. |
| **Aid** | What help was available or used during an attempt: none, hint, reveal or tutor. |
| **Due notice** | A notice (R6 §5) whose identity is one scheduled check of one review revision. |
| **Standing request** | A learner-originated durable instruction. It is a responsibility with a D09 standing grant and an occurrence policy. It is distinct from an offer, which the system originates and the learner may ignore. |
| **Entitlement** | A versioned, revocable grant of one work kind to one learner account and workspace, carrying its consent provenance (§5.6). |
| **Control interval** | The server-recorded period in which a verified human, not the agent, holds input authority over a session (§9.4). |

---

## 2. Current and target system maps

### 2.1 Current system (code at `d5c45ac`)

```mermaid
flowchart TB
  subgraph clients["Clients"]
    web["Web app: Chat, Coworker panel, Continue, Practice, Mastery, Reading, Work, Inbox"]
    cli["CLI and SDK (in-process, local admin)"]
    chan["Partner channels"]
  end
  subgraph proc["One API process, profile T1a: native auth, one worker, no reload"]
    turns["TurnApplicationService, TurnEngine, ChatOrchestrator"]
    domain["Domain routers: Mastery, Practice, Reading, Courses"]
    offers["LearningOfferService: 60 s scan, every worker"]
    srs["StudyReviewService: 2 s poll, in-process executor"]
    owner["ResponsibilityOwner thread: off by default, tracking only"]
    leader["BackgroundLeaderSupervisor: cron, Partners, source syncs, turn recovery"]
    listen["127.0.0.1 HMAC worker listener"]
  end
  subgraph stores["Durable stores"]
    chatdb[("chat_history.db: sessions, turns, events, notebook, Practice")]
    mastery[("mastery.sqlite3 per workspace")]
    offerdb[("learning-offers-v1.sqlite3 per workspace")]
    srdb[("study-reviews-v1.sqlite3, DELETE journal")]
    respdb[("responsibilities.sqlite3, WAL and FULL")]
    crondb[("cron jobs.sqlite3")]
    memfs[("memory L1-L3, journal, course notes: files")]
  end
  fixtures["Fixture workers: synthetic planner, effect preparer, U2"]
  web --> turns
  web --> domain
  web --> offers
  web --> srs
  web --> owner
  cli --> turns
  chan --> leader
  turns --> chatdb
  turns --> memfs
  turns -- "cron tool, ungoverned" --> crondb
  domain --> mastery
  domain --> chatdb
  offers -- "read only" --> mastery
  offers -- "read only" --> chatdb
  offers --> offerdb
  srs -- "read only pin" --> mastery
  srs -- "read only pin" --> chatdb
  srs --> srdb
  owner --> respdb
  leader --> crondb
  fixtures --> listen --> owner
```

Three facts shape everything that follows. The only executing durable work is the study-review executor, and it is outside the responsibility ledger (R6 M1, M3). Nothing an agent does reaches a native learning record (R4 §3–§4). Students are outside every durable path (R4 §5).

### 2.2 Target system

```mermaid
flowchart TB
  subgraph surfaces["Surfaces: projections only"]
    ui["Web: Chat, Continue, Study Suggestions, Practice, Mastery, Reading, Work, Inbox, History, Class"]
    other["CLI, SDK, linked channels: read and propose"]
  end
  subgraph authority["UCI process: single authority, profile T1a"]
    access["Native access adapter + entitlement check"]
    view["Learner view builder: typed source references"]
    sugg["Offer evaluator: local rules, no model"]
    workown["Work owner: responsibility owner with work kinds (study review folded in S2)"]
    occ["Occurrence engine: product clock, D09 grants"]
    notices["Notice projection: due notices, occurrence notices"]
    exec["Owner-hosted executor: model-only work kinds"]
    harness["Harness adapters: pinned completion, AVEN loop, remote, simulated"]
    effects["Effects owner and trusted dispatcher under G"]
    memown["Memory owner: D11, proposals only from workers"]
  end
  subgraph native["Native evidence owners"]
    practice["Practice store"]
    masteryown["Mastery LearningService and record_assessment"]
    reading["Reading store"]
  end
  subgraph remote["Separately provisioned workers"]
    local["P2 loopback workers"]
    managed["P3 enrolled remote workers, P4 browser, P5 desktop"]
    device["P6 paired personal device"]
  end
  providers["External providers: model APIs, LMS or calendar, mail or push"]
  ui --> access
  other --> access
  access --> workown
  access --> sugg
  sugg --> view
  workown --> view
  view -- "read only" --> native
  occ --> workown
  workown --> exec --> harness
  workown --> notices
  workown -- "native operation with provenance" --> native
  workown --> effects --> providers
  workown --> memown
  harness --> providers
  managed -- "signed commands, never storage" --> workown
  local -- "signed commands" --> workown
  device -- "signed commands" --> workown
```

### 2.3 Minimum durable boundaries now, and seams for later

| Boundary | Needed for S1? | Owner and store | Seam it leaves for the platform vision |
| --- | --- | --- | --- |
| Native evidence owner API with provenance | Yes | `PracticeStore.review` gains an optional origin record in `outcome_json` (`services/practice/storage.py:334`) | The same pattern for `record_assessment` (Mastery linkage, S2) and for Reading. |
| Outcome link and due notice records | Yes | Study-review ledger, schema v3, still a closed domain (OD-1) | Folded into the canonical ledger as `native_operations` and notices in S2. |
| Lease renewal and restart closure for the in-process executor | Yes | `StudyReviewLedger` plus `StudyReviewService` | The `WorkExecutor` port and the executor tiers (§7.2). |
| Offer store as a declared derived-suggestion store | Yes (classification only) | `learning-offers-v1.sqlite3` per workspace (OD-14) | Cross-workspace aggregation through the learner view, not through one offer store. |
| Entitlement record read by the access adapter | Built and tested, **not enabled** | `deeptutor/multi_user/entitlements.py` (new) | The student route in S3 after D-5, D-13 and D-14. |
| Executable responsibility parent with work kinds | No (S2) | Responsibility owner, new schema level | Specialist delegation, standing requests, remote placement. |
| Product occurrence clock | No (S2) | Container wiring (`app/container.py:293-302`) | Standing requests and monitors. |
| Enrollment, placement, takeover on Linux | No (S4–S6) | Owner plus enrolled workers | Browser and computer work. |
| Coordinated backup and in-place upgrade (D14) | No, but required before S2 | Operations | Any durable work that must survive restore. |

---

## 3. Constraints carried forward

The design respects all seventeen owner-approved non-negotiables in R6 §4a. The ones that bind most often are restated with the place each is honored.

| R6 §4a | Constraint | Where honored |
| --- | --- | --- |
| 1 | UCI is the single responsibility authority. Views, specialists and channels are projections or contributors. | §4.4, §7.1 |
| 2 | Canonical atomic admission and receipt (D01) | §7.3, §13 |
| 3 | The parent lifecycle relation is fixed. `stopping` or `ready` must not become parent states. | §7.4 maps study-review statuses onto attempt and control records |
| 4 | Single host, single process, stop-confirmed owner; `workers != 1` is unsupported | §4.5, §12.5, OD-16 |
| 5 | No network call inside a ledger transaction. Unknown stays unknown. No blind resend. | §7.5–§7.9 |
| 6 | Workers never open canonical storage | §9.2; the owner-hosted executor is recast as part of the owner (OD-2) |
| 7 | Exact-action approval, per surface and operation, five-minute expiry, no chat or voice "yes" | §10.2 |
| 8 | Shared ceilings with atomic worst-case reservation | §10.5 |
| 9 | Standing admission is explicit, versioned, bounded and revocable | §6.2 |
| 10 | One scoped learned-memory write owner | §5.5, OD-11 |
| 11 | Record-class governance and coordinated backup | §12.7, OD-5 |
| 12 | Public responsibility interface is HTTP commands and reads plus SSE | §11.3 |
| 13 | Fresh-only schema levels until in-place upgrade ships with backup and restore fencing | §15.2; S2 builds the upgrade together with D14 rather than reopening S3-D2 |
| 14 | Slice-by-slice delivery with independent review and owner approval | §17 |
| 15 | Child-safety exclusions stay | S1 keeps them. S3 expands only behind OD-4. |
| 16 | Assisted and independent evidence stay separate | §5.4, §17.3; writing a check through Practice is still listed as OD-3 |
| 17 | A/B/C persistence levels; show availability with freshness, never a stale animated "running" | §11.5 |

Three items in R6 §4b look stale. This document resolves each one as an owner decision rather than by assumption: D05 placement (OD-2), the separate study-review and offer stores (OD-1, OD-14), and the "Ready to review" mapping (OD-19).

---

## 4. Candidate designs and recommendation

### 4.1 Design A: extend the native responsibility and learning paths (recommended)

**Idea.** Keep every existing owner. Make the responsibility parent executable through typed work kinds. Fold the study-review domain into it once in-place upgrade and coordinated backup exist. Wire the existing occurrence engine to a real product clock for standing requests. Keep offers as a separate derived-suggestion store. Connect work to learning outcomes only through native owners' own write paths, with provenance and an outcome link.

**Owners.** Native access adapter (identity, scope, entitlement). Responsibility owner thread (admission, lifecycle, attempts, receipts, notices, accounting, effects arbitration under `G`). Native Mastery, Practice and Reading owners (settled evidence). Offer store (suggestions). Memory owner (D11).

**What changes.** These changes are additive. They add schema levels, an executor port, harness adapters, an entitlement record and a provenance field on native writes. Existing tables keep their meaning.

**Failure model.** It reuses the proven patterns: command receipts, fenced attempts, stage checkpoints, `unknown` effect outcomes, original-operation lookup, and restart closure by incarnation.

**Where it strains.** It stays single host. Until the S2 fold it runs two closed domains beside the canonical ledger (study reviews, offers). It extends the approval treadmill: every widening needs an owner round (R6 §7).

### 4.2 Design B: one new durable agent-work coordinator

**Idea.** Introduce `deeptutor/services/agent_work/` with one store `agent-work.sqlite3` and one coordinator that owns every unattended item: study reviews, offers, occurrences, legacy cron, effects preparation and notices. It defines a single generic `work_item / work_attempt / work_receipt` model with a plugin per kind. Per-feature ledgers are migrated into it and retired.

**Owners.** The new coordinator owns all work. Native evidence owners remain. The responsibility owner either becomes a client of the coordinator or is absorbed into it.

**Strengths.** It gives one schema, one poll loop, one lease implementation and one place for payer ceilings. Today's three meters and four receipt tables collapse into one.

**Where it fails.** It re-derives decisions the programme has already approved and qualified: D01 receipts, the parent relation, S4-D1 guarded approve-and-run, and N6 occurrence identities. Each would need re-qualification at L2 before any learner benefit appears. It must migrate four live stores at once, with no in-place upgrade or backup fencing (S3-D2, D14). It tempts a generic "work item" status that blurs run outcome with owner closure (R6 §5) and assistance with independence.

### 4.3 Design C: external durable workflow engine or harness-owned execution

**Idea.** AVEN keeps identity, policy, approvals and learning evidence. Execution, schedules, retries and checkpoints move to an external durable-workflow service (a Temporal-class engine) or to a harness server in the AionCore or OpenFuse style (R1 §1, R2 §1.1). AVEN admits work and hands it over through signed callbacks.

**Owners.** The engine owns execution history and timers. AVEN owns the parent record, approvals and evidence. Two authorities hold overlapping state, and reconciliation joins them.

**Strengths.** Mature retries, timers and multi-host execution. A natural home for long-running specialist work.

**Where it fails.** D04 (UCI-native bounded execution) and D03 access (workers never open storage, the UCI process mediates all access) would both need reopening. Every effect would cross two commit points, the engine's and AVEN's, which is the four-commit-point problem R1 §2.1 found in OpenDots. The studies show harness recovery that "cannot prove exactly-once effect or restore a model's execution point" (R1 §1.1). No study offers L3 recovery evidence (R1 §8.2, R2 §9). A new service with its own database, upgrades and on-call is a large operational cost for a single-host product. Learner outcomes would still be proved inside AVEN, so the engine adds nothing to that proof.

### 4.4 Scored comparison

Scores run from 1 (poor) to 5 (strong) for AVEN's current profile and the first three slices. Each score is an [inference] from the cited evidence.

| Criterion | A: native extension | B: unified coordinator | C: external engine | Basis |
| --- | --- | --- | --- | --- |
| Ownership clarity | **4**: one parent owner plus named evidence owners; two closed domains until S2 | 4: one owner, but it blurs suggestion, work and notice ownership | 2: split history between the engine and AVEN | R6 §4a-1; R1 §2.1 four commit points |
| Isolation | **3** now, 4 after S4 placement tiers | 3: same process model | 4 for execution; data leaves the trust domain | R2 C1, F20 |
| End-to-end failure recovery | **4**: reuses qualified fenced attempts, `unknown` effects and lookups | 2: must rebuild and re-qualify | 3: strong timers, weak cross-store effect consistency | R5 §5 seams; F6, E7 |
| Operational cost | **4**: SQLite, one host, existing operator files | 3 | 1: new service, database and runbooks | R3 §7 |
| Migration risk | **4**: additive levels; attended path untouched | 1: four stores at once, no in-place upgrade | 2: dual-run and callbacks | R6 §4a-13; D14 not started |
| Ability to prove learner outcomes | **5**: outcome links into native owners with provenance | 3: possible, but evidence semantics risk being genericised | 2: outcomes remain in AVEN; the engine adds a hop | R4 §3, §6 hooks |
| **Total (of 30)** | **24** | 16 | 14 | |

### 4.5 Recommendation and what would change it

**Recommend Design A.** It is the only design that delivers a learner-visible gain in the first slice without re-qualifying approved mechanics, and the only one that proves outcomes where outcomes are owned.

The choice would change under these conditions:

1. **Multi-host availability becomes a requirement**, for example an institution contract with an availability target one host cannot meet. That reopens D03 and D06 (OD-16). The likely answer is still Design A's owners, rehosted on a store with database-clock leases and `skip locked` claims (E5), not Design C.
2. **More than two further closed domains appear before the S2 fold.** At that point Design B's consolidation benefit outweighs its migration cost. The signal is a third per-feature SQLite ledger with its own receipts.
3. **An external harness reaches L3 with app-state checkpoints, required usage reporting and effect mediation** (R2 §6 rows). Then Design C becomes right for *specialist delegation only*, as a harness adapter under Design A's owner (§8.4), never as the owner.
4. **S1 measurement shows no benefit, or harm**, from the later-check path (§12.3 thresholds). Then the agent's first investment moves from review-and-check to teacher preparation (S3), and the outcome-link machinery is kept for that.

Assumptions behind the recommendation: the qualified profile (T1a) remains the deployment target through S3, pilot cohorts stay below one host's capacity, and owners continue to approve per-slice widenings.

---

## 5. Domain 1: identity, context and learner evidence

### 5.1 Who owns what

| Thing | Owner today | Target owner | Store and durability | Authority boundary |
| --- | --- | --- | --- | --- |
| Account, role, preset, disabled | `multi_user/identity.py` | Unchanged | `data/system/auth/users.json`, file plus lock | Admin writes. The adapter re-reads it at every unattended step (`container.py:185-232`). |
| Workspace | `services/workspace/catalog.py` | Unchanged | `workspaces.sqlite3` per account | `current_account` rechecks kind, existence and archive (`container.py:217-229`). |
| Learning policy (child account) | `multi_user/grants.py`, `learning_access.py` | Unchanged | `grants/<uid>.json` | Admin or a guardian with `manage_restrictions`. A guardian cannot change `allowed_capabilities` (R4 §5). |
| Guardian relationship | `multi_user/guardians.py` | Unchanged, gains a consent record (S3) | `guardians.json` | Admin grants it. Permissions are `assign_materials`, `manage_restrictions`, `view_reports`, `reset_credentials`. |
| Entitlement to a work kind | none | `multi_user/entitlements.py` (new) | `data/system/learner-entitlements.sqlite3` | Guardian or institution admin issues it. The access adapter reads it (§5.6). |
| Class, roster, teacher assignment | none (R4 §7) | `deeptutor/services/classroom/` (new, S3) | Institution-scoped SQLite | Teacher within a class. Institution admin for rosters. |
| Session and turn | `services/session/*` | Unchanged | `chat_history.db` per account and workspace | Turn admission (`app/service.py:147-278`). |
| Native evidence | Mastery, Practice, Reading owners | Unchanged; gains provenance on agent-originated writes | Per-workspace SQLite | Native owner APIs only. |
| Work, attempts, receipts | Study-review ledger; responsibility ledger (tracking) | Responsibility owner with work kinds (S2) | `responsibilities.sqlite3`, WAL and FULL | Owner thread; workers use signed commands. |
| Suggestions | Offer store | Unchanged (OD-14) | `learning-offers-v1.sqlite3` per workspace | Evaluator and the learner's own actions. |
| Learned memory | Seven writers across six mechanisms (R8 §1.4) | One owner per D11 (OD-11) | Account memory directory plus the N7 tables | Workers and models propose. The owner writes. |
| The agent's durable identity | none | **No separate principal.** The agent is recorded as an *initiator* (`origin`) on records, never as the authority. | Columns on work and notice records | Authority is always the account (or a guardian or teacher) re-resolved at use time. |

The last row is a deliberate choice [decision]. A separate "agent account" would create a second principal that could hold grants, which is the single-owner collapse R1 C3 and R2 F23 warn against. A specialist (S4) gets a *specialist principal* that exists only inside an authority envelope bound to one parent and one scope version (R6 §5). It requests escalation and never self-grants.

### 5.2 How evidence contributes to a scoped learner view

The learner view is built on demand by `deeptutor/app/learner_view.py` (new, S2; S1 uses the existing pin resolver). It reads only through native read-only seams: `LearningStore.read_due_review_snapshots` (`learning/storage.py:1686-1742`), `PracticeStore.read_due_mistakes`, `read_study_review_question`, reading positions and the learner profile. It applies this precedence when sources disagree:

1. **Explicit learner intent:** a deferred objective, a learner mastery override, an offer correction (`already_know`, `wrong_topic`), offer preferences, course instructions.
2. **Teacher assignment** inside a class the learner belongs to (S3). It scopes materials and due dates. It never overrides the learner's own corrections about what they know.
3. **Settled assessment:** independent, non-voided quiz attempts; Practice re-checked objective answers; linked assessments with trusted linkage.
4. **Activity:** reading positions, guided progress, Practice self-reports (labelled `self_report`).
5. **Inference:** repetition state, review queue, learning stage, offer eligibility.
6. **Model summary:** journal, memory L2 and L3, course `agent_notes`, teaching observations. These are never presented as evidence. R4 §2 found that `course_study/capability.py:208-214` frames `agent_notes` "as evidence". S3 relabels that prompt block "earlier assistant notes (unverified)" [decision].

A learner override never impersonates evidence (`policy.py:140-148`), and that rule is kept. The two "I know this" claims, the offer `already_know` correction and `LearnerMasteryOverride`, live in two stores and are not reconciled (R4 §3). The target reconciles them by reading, not by copying. The offer evaluator treats a current `LearnerMasteryOverride` as a suppression reason `learner_claim`. The `already_know` action offers an explicit second step, "Also mark this as known in Mastery", which calls the existing override route. Neither writes the other's store implicitly.

Accommodations do not exist today; a search finds only `reading_level` and `explanation_style` (R4 §6). S3 adds `accommodations` to the account learner profile as a list of `{kind, value, source: self|guardian|institution, version, set_at}`. The learner view treats them as `fact` when the source is guardian or institution and as `self_report` otherwise.

### 5.3 Typed source references

```python
# deeptutor/core/learner_view.py  (new; core holds values and protocols only)
from dataclasses import dataclass
from typing import Literal, Protocol

EvidenceCategory = Literal[
    "fact", "self_report", "assignment", "activity",
    "settled_assessment", "inference", "model_summary",
]
SourceOwner = Literal[
    "mastery", "practice", "reading", "course", "task_board", "journal",
    "memory", "offer", "study_review", "classroom", "learner_profile",
]

@dataclass(frozen=True)
class SourceRef:
    owner: SourceOwner
    kind: str                 # e.g. "objective", "notebook_entry", "material"
    record_id: str            # path_id:kp_id, entry_id, material_id ...
    revision: str             # native revision or schedule digest; "" when the owner has none
    category: EvidenceCategory
    observed_at: float        # when the reader saw it
    valid_until: float | None # freshness horizon; None means "recheck on every use"
    available: bool           # current availability at observation time
    workspace_id: str
    provenance: tuple[str, ...] = ()  # e.g. ("assessment_attempt:<id>", "turn:<id>")

@dataclass(frozen=True)
class LearnerViewPin:
    purpose: str              # "offer", "study_review", "check", "teacher_report"
    refs: tuple[SourceRef, ...]
    digest: str               # sha256 over canonical refs plus the passages actually used

class LearnerViewReader(Protocol):
    def read(self, account_id: str, workspace_id: str, purpose: str) -> tuple[SourceRef, ...]: ...
    def recheck(self, pin: LearnerViewPin) -> Literal["current", "changed", "withdrawn", "unknown"]: ...
```

Revision semantics differ by owner, and the reference records the owner's own revision instead of inventing a new one:

| Owner | Revision used | Gap and handling |
| --- | --- | --- |
| Mastery objective | `mastery_paths.revision` (CAS) plus the objective fingerprint `(name.casefold(), type)` | Evidence ordinals are not stable identities, and native quiz evidence has `evidence_id = ""` (R4 §1.1). A pin to Mastery evidence therefore pins the **objective**, not an attempt. |
| Mastery schedule (offers) | `sha256(due_at, last_scheduled_at)` (`learning_offer_signals.py:80`) | A schedule revision only. Kept as the offer key. |
| Practice entry | `practice_review_state.version` plus the passage digest | `version` changes when the question, options or key change (`practice/storage.py:58-85`). |
| Reading position | none; `updated_at` only | Category `activity`, with `valid_until = None`. Never pinned as evidence. |
| Journal, memory, course notes | none | Category `model_summary`. Never pinned into work as evidence. |

### 5.4 Fact, inference, activity, settled assessment and model summary in practice

Every record this design creates names its category, and every surface labels it. Three rules matter most.

- **An agent-originated or retried assessment defaults to assisted unless it is proved unaided.** `QuizAttempt.independent` defaults to `True` (`learning/models.py:139`), which is a hazard for any new writer (R1 C1). A new writer must pass `independent`, `hints_used` and the aid record explicitly. A conformance test fails any agent-originated write that relies on the default.
- **A check counts as unaided only if the server can show that no hint, reveal or reference was available between the start of the attempt and its submission.** Exposure before the attempt (for example, the reference seen in a review 12 h earlier) is recorded separately. It does not make the attempt "aided", but it changes the claim from "independent mastery" to "delayed retrieval after review" (§17.3).
- **Linked retention evidence is not mastery.** `record_assessment` with trusted linkage writes `LearningEvidence` and reschedules the objective (`learning/assessment.py:301-387`). It does not create a `QuizAttempt`, so `learning_stage` reports at most `practiced_not_demonstrated` for it (`learning/policy.py:110-125`) [code]. This is the correct semantics for an agent-mediated check, and S2 relies on it.

### 5.5 Corrections, withdrawal and derived views

| Derived thing | Rebuildable? | How a correction or withdrawal propagates today | Target |
| --- | --- | --- | --- |
| Offer | Yes, from native state | Revision or evidence mismatch moves it to `suppressed/stale` on the next checked scan (`learning_offer_store.py:322-325`). | Unchanged. Add `learner_claim` suppression (§5.2). |
| Study review pin and result | Yes, by re-resolving the source | A digest mismatch projects `withdrawn` on every read and write (`app/study_review.py:266-310`) [test-run R8]. | Unchanged. Add source-deletion withdrawal (row below). |
| Mastery topic source availability | No recompute | `available` flips only on a grounding failure; deleting a KB, book or notebook does not flip it (R8 §4). | **OD-13**: compute availability at read time for offers and pins in S2, and publish a withdrawal on deletion in S3. |
| Memory L2 and L3 | Approximate, via reset and LLM re-run | A later correction in an already-consolidated session is never re-read, because selection is by id-set difference, not fingerprint (R8 M-1) [synthetic-run]. Deleting a session leaves the L2 entries that cite it (M-2). | Repair (§15.3): select by entity fingerprint, and mark entries whose sources are gone as `source_withdrawn`, excluded from L3 injection until the user confirms. Long term, the D11 owner holds memory as approved versions (N7 style). |
| L3 preferences, journal, course `agent_notes` | No; primary model-written records | Only through the workbench for preferences. No correction path for the journal or notes (R8 rows E and F). | **OD-11**: for learning-policy accounts these writers become proposals to the D11 owner. For adults, add a user correction route and a "written by AVEN" label in S3. |
| Evidence from an abandoned branch | n/a | Branch abandonment withdraws nothing; Mastery evidence, Practice receipts and memory from a regenerated or edited-away branch remain authoritative (R8 §3.4). | **OD-12** recommends: learning evidence is turn-independent, by design and documented. A learner who regenerates an answer has still answered. Memory consolidation reads only the selected branch path (repair M-4). |

An authorized reader rebuilds a derived view by calling `LearnerViewReader.read` for the purpose. A pinned view is checked with `recheck(pin)`. `withdrawn` is final for that pin. `changed` makes the dependent item stale (offers) or withdrawn (reviews), according to that owner's existing rule. `unknown` withholds content and shows the generic unavailable state, which is today's behavior for an indeterminate source check (`spec/backend/api-responsibilities.md`, private study review section).

### 5.6 Entitlement: the authorized expansion seam

The native access adapter denies every learner-preset and learning-policy account in both the foreground and background checks (`container.py:124-125, 206-207`). S1 does not change that behavior. It adds the seam and its negative tests so that S3 can open it on evidence.

```python
# deeptutor/multi_user/entitlements.py  (new in S1; read only when the S3 flag is on)
from dataclasses import dataclass
from typing import Literal

WorkKind = Literal["private_study_review", "guided_check", "study_suggestions"]

@dataclass(frozen=True)
class Entitlement:
    entitlement_id: str
    account_id: str
    workspace_id: str
    work_kind: WorkKind
    version: int                      # monotonic; any change is a new version
    granted_by: str                   # guardian or institution-admin account id
    grantor_role: Literal["guardian", "institution_admin"]
    consent_record_id: str            # the guardian consent record (S3)
    age_band: Literal["6-8", "9-12", "13-15", "16-17"]
    model_profile_id: str             # pinned, age-appropriate model profile
    issued_at: float
    expires_at: float                 # finite; no open-ended grant
    revoked_at: float | None

class EntitlementReader(Protocol):
    def current(self, account_id: str, workspace_id: str, kind: WorkKind, now: float) -> Entitlement | None: ...
```

Table sketch, `learner_entitlements`: primary key `entitlement_id`; `UNIQUE(account_id, workspace_id, work_kind) WHERE revoked_at IS NULL AND expires_at > now` (enforced by the owner, since SQLite partial indexes cannot use `now`); `CHECK(expires_at > issued_at)`; append-only `entitlement_events(entitlement_id, version, action ∈ {issue, revoke, expire}, actor, at)`.

When the S3 flag is on, the adapter's learner branch changes from "deny" to "deny unless `EntitlementReader.current(...)` returns a live entitlement for the requested work kind". Every other predicate stays: native JWT, no device credential, role and username stability, workspace scope, and archive-on-write. §17.4 lists the evidence required before that flag can be turned on.

---

## 6. Domain 2: proactivity

### 6.1 Two different things: offers and standing requests

| | Offer (system-originated suggestion) | Standing request (learner-originated instruction) |
| --- | --- | --- |
| Who starts it | The evaluator, from a native signal | The learner, by an explicit admitted request |
| Record | `offers` row in the per-workspace offer store (`learning_offer_store.py:31-59`) | Responsibility parent plus an `n6_grants` standing grant plus an `n6_policies` row |
| Authority | None. Only "accept" creates work (R6 §5 Offer). | D09: explicit, versioned, bounded (`max_occurrences`), revocable grant |
| Consent | Visible consent plus preferences revision (`learning_offer_store.py:115-128`) | The grant itself. Revocation fences future occurrences. |
| Model use | Never during evaluation | Only inside the grant's envelope, after local preconditions pass |
| Available | S1 (adult pilot, existing) | S2 (needs the product occurrence clock, OD-8) |
| Example | "Review: derivative of ln x is due in Practice" | "On weekdays at 18:00 London time, if Practice items are due, prepare a study review and tell me in AVEN." |

A **due notice** for a scheduled check is neither. It is an intrinsic notice of work the learner already started: the learner's own `advance` scheduled the check. It exists from S1, and it requires the learner's explicit "remind me in AVEN" choice on that check (§6.4).

### 6.2 Triggers, input revisions, occurrence keys

| Trigger | Occurrence key | Input revision pinned | Evaluated by |
| --- | --- | --- | --- |
| Offer scan (60 s, or `notify()`) | `signal_id = sha256(account, workspace, kind, resource, item, revision)[:32]` (`learning_offer_store.py:302-304`) | Schedule revision plus `evidence_id`, `evidence_at` | Local, no model |
| Due notice (S1) | `(review_id, revision, "check_due")`, unique | Guidance `version` at scheduling, review revision, pin digest | Local, in the study-review worker loop |
| Standing request slot (S2) | `n6_occurrences UNIQUE(account, workspace, responsibility, slot_at)` (`occurrence_schema.py:80-90`) | Policy revision, scope version, grant id | Local precondition, then the work kind's executor |
| Event trigger (S5, for example a course change) | `n6_signals PRIMARY KEY(account, workspace, responsibility, event_id)` | Source revision of the watched resource (F13: fence on source revision, not page hash) | Local diff; a model only for a reviewed summary |

Every scheduler writes its occurrence row **before** it does any work and in the same transaction as the queued work (E4, F12). Legacy cron writes its state after the run, with no occurrence identity, which is why it repeats after a crash and re-arms after a cancel (R3 V4). Learner proactivity never uses it (§15.3).

### 6.3 Schedules, timezone, catch-up and coalescing

- **Timezone.** Every learner-facing schedule stores an IANA zone (`LearningOfferPreferences.timezone`, `occurrence_policy` `zone`). Slots are computed in that zone and stored in UTC. A DST gap skips the nonexistent local time. A DST repeat fires once, because the occurrence key is the UTC slot.
- **Catch-up for notices.** A late notice slot within the policy's `grace_minutes` fires. One beyond grace is recorded `suppressed/grace_elapsed` and is not replayed (E2, E3, `occurrence_policy.py:64-65`). Several due checks coalesce into one Inbox count and one Continue ordering, not into several notices.
- **Catch-up for learning due-ness.** None is needed, because due-ness is never dropped. Practice and Mastery due state stays owned by their schedulers. A missed notice changes nothing about what is due (R1 C2). The guided check stays due until it is submitted, the review expires or the source is withdrawn.
- **Catch-up for standing-request work.** At most one occurrence per policy is admitted after downtime, the latest slot within grace. Older slots are recorded `suppressed/grace_elapsed`. This prevents legacy cron's "run once now" from producing Monday's review on Thursday (R1 C2).

### 6.4 Budgets, quiet hours, interruption limits, feedback, consent withdrawal

| Control | Offers (existing) | Due notices (S1) | Standing requests (S2) |
| --- | --- | --- | --- |
| Daily cap | `daily_cap` 1–3 per phase (`learning_offer_store.py:79`) | At most one due notice made available per account per local day; further checks are shown in Continue without a notice | `max_notices_per_day` 1–3 (`occurrence_schema.py:106`) plus grant `max_occurrences` |
| Quiet window | `days`, `start_minute`, `end_minute`, `timezone` | Snapshot of the learner's window at scheduling (default 08:00–21:00 local, editable) | Policy `quiet_start_minute`, `quiet_end_minute` |
| In-window behaviour | Offer becomes eligible | Notice `deferred` until the window opens, then `available` | Notice `deferred`; the occurrence's work may still run |
| Feedback | `dismiss`, `snooze_*`, `already_know`, `wrong_topic`, `stop_kind`, `undo` | `acknowledge`, "Not now" (defer to the next window), "Stop reminders for this check" | Pause, revoke, revise policy |
| Consent withdrawal | Preferences revision fences visible state; shadow consent never enables visible (`:115-128`) | Turning reminders off suppresses pending notices with reason `opt_in_off` | Grant revocation; the trigger refuses further admitted occurrences (`n6_occurrence_grant_limit`) |
| Interruption limit | Offers never interrupt; they appear in Study Suggestions | A notice adds one Inbox count and a Continue chip. No banner on the current page, no sound, no external delivery. | Same as due notices until an external channel exists (S5) |
| Explanation | Live title plus kind | "You scheduled this check on Mon 19:20 after guided review of …" | "Your weekday 18:00 request found 3 due Practice items" |

**Interruption** means any surfacing that competes for attention outside the surface the learner is using. In S1 the only interruption is the Inbox count. An item's position in Continue is not an interruption.

**Explanation rule** [decision]. Every surfaced item carries a server-built `why` record: `{trigger, rule_id, source_refs (§5.3), scheduled_by, scheduled_at, due_at}`. The UI renders it from that record only. No model writes an explanation of why something was surfaced (R1 C5).

### 6.5 What is evaluated locally, what consumes a model, what needs a reviewed scope

| Step | Where | Model? | Authority needed |
| --- | --- | --- | --- |
| Signal scan, eligibility, caps, quiet window, staleness, notice release | Offer evaluator; study-review worker loop | No | Current account access (`current_account`) |
| Draft and verify a study review after accept | Owner-hosted executor, pinned model, no tools (`runtime/turn_engine.py:34-56`) | Yes, reserved per stage | Accepted review receipt |
| Standing request work | Executor under the grant envelope | Yes, if the work kind uses one | D09 grant plus current scope version |
| Anything with tools, egress, other people's data or external effects | Separate worker; effects owner | Possibly | Reviewed scope (an admitted responsibility with an authority envelope) and, for effects, exact approval |

### 6.6 Invalidating queued work when a source changes or a later outcome arrives

| Event | Offer | Review in queue or working | Scheduled check and its due notice |
| --- | --- | --- | --- |
| Native schedule revision changes (any new graded review) | `suppressed/stale` on the next checked scan | Unaffected; passages exclude schedule state (R4 §3, [test-run R8]) | Unaffected. The check is about the pinned item. |
| Pinned passage or question changes (digest mismatch) | Stale when the revision also moved | Worker raises `ReviewSourceChanged` and blocks; reads project `withdrawn` | Check unavailable. Notice `suppressed/stale`. |
| Learner reviews the same Practice entry natively before the check is due | Stale (new revision) | n/a | **New in S1:** the notice is suppressed `superseded_by_native`. The check stays available, labelled "You practised this in Practice on Tue 09:12". The outcome link records `preceded_by_native = true`. |
| Learner loses pilot membership, workspace or account | Evaluator stops for that member | `fence_ineligible` blocks queued and working revisions (`study_review_ledger.py:853-874`) | Notice `suppressed/access_lost`. The check route returns the generic 404. |
| Review expires (retention ≤ 30 days) | n/a | `retire_expired` scrubs content (`:876-907`) | Guidance scrubbed. The outcome link keeps identifiers only (§13.4). |
| Teacher withdraws assigned material (S3) | Offers citing it become stale (C6) | Withdrawn by the read-time availability check (OD-13) | Suppressed `stale` |

---
## 7. Domain 3: durable orchestration and system ownership

### 7.1 Who admits work

| Work | Admitting owner (S1) | Admitting owner (target, after S2) | Admission record |
| --- | --- | --- | --- |
| Private study review | `StudyReviewLedger.admit` via `owner.study_review_ledger()` (`owner.py:292-319`) | Responsibility owner, work kind `private_study_review` | `study_review_receipts` today; `command_dispositions` after the fold |
| Guided progression and check | `StudyReviewLedger.guided_action` | Same owner, as learner commands on the parent | Version plus last-command replay today; a command receipt row in S1 (§7.3) |
| Standing request | not available | Responsibility owner (`admit`) plus N6 `configure` | `command_dispositions` and `n6_commands` |
| Offer | Offer evaluator (no admission; offers carry no authority) | Unchanged | `offers` and `events` rows |
| Effect | Effects owner under `G` (fixture today) | Unchanged; real adapters from S5 | `effect_command_receipts`, `effect_attempts` |
| Attended chat turn | `TurnApplicationService.start_turn` | Unchanged | `turn_submissions`, `turns` |

No surface admits work by itself. Chat, Coworker, linked channels and the CLI can *propose*, for example through the existing draft handoff `stageResponsibilityDraft`. Admission is always an owner command with a client command ID, against the current native access proof.

### 7.2 Definitions and their relation to chat turns

| Term | Meaning in this design | Today |
| --- | --- | --- |
| Responsibility | The parent: accepted outcome, scope versions, limits, audience, lifecycle (R6 §5) | Tracking only |
| Plan | The owner-adopted decomposition of a scope version into assignments. A model-written plan is a **proposal** until the owner adopts it into a revision. Learner work kinds have fixed plans, so no model plans them before S4. | `planning_checkpoints` holds one unadopted proposal (`ledger.py:496-503`) |
| Assignment | A bounded piece of requested work with an output contract | `planning_assignments`, synthetic only |
| Attempt | One concrete execution of an assignment, with lease, fence, incarnation, usage and outcome | `planning_attempts`; `study_review_attempts` |
| Checkpoint | Owner-accepted durable progress that a replacement attempt reuses. A heartbeat is not progress. | Study-review `phase` plus `draft` |
| Operation | One identified side effect. An **effect operation** reaches an external provider and is keyed by `operation_id` (`effect_attempts`). A **native operation** writes to an AVEN evidence owner and is keyed by a deterministic native request ID (§7.5). | Effect operations only |
| Result | A run outcome (`ready`, `partial`, `failed`) with artifacts and verification. It is not owner closure. | Study-review `result` |
| Receipt | The durable original disposition of one command (command receipt), or the durable outcome of one operation (operation receipt) | Several receipt tables, one pattern |
| Artifact | Bytes with a digest, assurance dimensions (produced, mechanically checked, substantively reviewed, human accepted, delivered), custody and source references | U2 and computer artifacts; study-review Markdown download |

**Relation to chat turns.** A chat turn is attended interaction with replay-only recovery (R5 §2a). This design gives turns three roles and forbids a fourth:

1. A turn may answer and teach, as today.
2. A turn may propose work, through the draft handoff, which the learner then admits on the Work surface.
3. A turn ID may be recorded as provenance on a record the turn caused, for example `source.turn_id` on a pin.
4. **Forbidden:** a turn as the durable wait for unattended work. `ask_user` parks a coroutine on a process-local queue, which dies with the process (`executor.py:185-221`). A durable wait is a parent in `waiting` with a named blocker, or a guided phase.

From S2, a work result may post a message into a conversation only through `TurnApplicationService.start_turn`, with the deterministic `client_submission_id = "work:<attempt_id>:<seq>"` and a visible origin label. This inherits model grants, the tool whitelist, learning policy and turn leases (R3 seams).

### 7.3 Lifecycles

**Study-review revision (existing record statuses, kept).** `stopping` and `stop_not_confirmed` are record statuses on the work item. They are not parent states (R6 §4a-3, M11).

```mermaid
stateDiagram-v2
  [*] --> queued: admit (command receipt)
  queued --> working: claim (lease, attempt row)
  working --> working: checkpoint or renew (S1)
  working --> ready: finish verified
  working --> partial: finish with gaps
  working --> failed: verification_failed or provider_unavailable (retry allowed if known ended)
  working --> blocked: access_changed or source withdrawn (fence_ineligible)
  working --> stopping: cancel while a call may be in flight
  stopping --> cancelled: known ended
  stopping --> stop_not_confirmed: lease expired, call may still be in flight
  queued --> cancelled: cancel
  failed --> queued: retry (attempts below 3)
  blocked --> queued: retry after access returns
  ready --> completed: owner Mark complete
  partial --> accepted_partial: owner Accept as partial
  ready --> queued: request_changes (new revision)
  partial --> queued: request_changes (new revision)
  completed --> [*]
  accepted_partial --> [*]
  cancelled --> [*]
```

**Guided progression with a native check (S1).** The new elements are `binding`, the `submitted` phase that holds a pending native operation, and the notice states. The guidance CHECK constraints at `study_review_ledger.py:145-157` change accordingly (§13.4).

```mermaid
stateDiagram-v2
  [*] --> question
  question --> question: help (aid recorded)
  question --> comparison: answer or reveal
  comparison --> question: advance (more practice)
  comparison --> scheduled: advance after last, due_at = now + 12 h, within expiry and pilot end
  comparison --> finished: advance after last, no room before expiry
  scheduled --> due: clock reaches due_at (projection only)
  due --> submitted: check submitted (native binding, operation pending)
  submitted --> checked: native owner recorded or refused with reason
  due --> checked: check submitted (private binding, self-assessment)
  checked --> [*]
  finished --> [*]
```

```mermaid
stateDiagram-v2
  direction LR
  [*] --> deferred: scheduled with remind, due_at outside window
  [*] --> pending: scheduled with remind, due_at inside window
  pending --> available: due_at reached inside window, daily allowance free
  deferred --> available: window opens, still due
  pending --> suppressed: superseded_by_native, stale, access_lost, opt_in_off, cap
  deferred --> suppressed: same reasons
  available --> acknowledged: learner opens check or acknowledges
  available --> suppressed: check submitted elsewhere, stale, access_lost
  acknowledged --> [*]
  suppressed --> [*]
```

**Mapping to the parent relation after the S2 fold (OD-19).** The parent relation is not extended. Run outcome and owner closure stay separate (R6 §5).

| Study-review status | Parent state | Blocker or control record |
| --- | --- | --- |
| `queued` | `running` | Assignment queued; execution is authorized and outstanding |
| `working` | `running` | Attempt open |
| `ready`, `partial` | `waiting` | Blocker `owner_review` (a new blocker value; today the CHECK allows only `execution_unavailable`, `ledger.py:293`) |
| `failed` (retryable) | `waiting` | Blocker `needs_decision`. A retry is a new attempt. |
| `blocked` | `waiting` | Blocker `access_changed` or `source_withdrawn` |
| `stopping`, `stop_not_confirmed` | `cancelled` | Control record `stop_requested`, not yet `stop_confirmed`. "Stopping…" and "Stop not confirmed" in the UI. |
| `completed` | `completed` | Owner closure |
| `accepted_partial` | `partially_completed` | Owner closure |
| `failed` with attempts exhausted and owner closed | `failed` | Owner closure |

This follows the concept: `cancelled` commits at once, and acknowledgment lags on control records. The UX spec's mapping of "Ready to review" to `running` (R6 §4b) is rejected because `running` means outstanding authorized execution.

### 7.4 Leases, fencing, checkpoints and contention

| Concern | Rule | Where |
| --- | --- | --- |
| Claim | One transaction: select the oldest eligible revision, insert an attempt with a fresh `lease_id`, set `working`, increment `attempts` (cap 3) | `StudyReviewLedger.claim` (`study_review_ledger.py:669-713`), kept |
| Lease renewal | **New in S1.** While a stage runs, the executor renews every 60 s: `UPDATE … SET lease_expires_at = min(now + 180, expires_at) WHERE id = ? AND revision = ? AND lease_id = ? AND status = 'working' AND lease_expires_at > now`. A renewal that touches 0 rows means the executor lost the lease. It cancels its local task and writes nothing further. | `StudyReviewLedger.renew` (new); `StudyReviewService._work` heartbeat |
| Fencing | Every checkpoint, usage settlement and finish requires `_active(row, revision, lease_id, now)` (`:715-722`). A stale holder's writes return `False` [synthetic-run R3 V3]. | Kept |
| Incarnation | **New in S1.** `study_review_attempts.owner_incarnation`. At startup the owner closes every open attempt of an earlier incarnation with basis `owner_restart` and marks unsettled usage `held`. It does not wait 180 s for the lease to lapse. This mirrors `close_restart_attempts` in the canonical ledger (`ledger.py:3001`). | `StudyReviewLedger.close_restart_attempts(incarnation)` |
| Checkpoint | Stage-level: `reading`, then `drafting` with the draft saved, then `verifying`, then `verified`. A replacement attempt resumes at `verifying` when a draft exists. A model call inside an interrupted stage is repeated and metered again. | Kept |
| Contention | One claim in flight per process. Members are served oldest first. A study review never shares a lease with a chat turn or a Mastery path lease. | Kept |
| Timeout | 65 s per provider stage. Lease 180 s, renewed. Absolute deadline is the review expiry. | `app/study_review.py:31-33` |
| Revocation | `fence_ineligible(eligible)` each poll (2 s), plus a read-time recheck on every request (`study_reviews.py:162-173`) | Kept |

For the canonical ledger after S2, the same rules apply with an integer `fence` per assignment and the in-memory `LeaseTable` (`leases.py:38-83`) as the timer. The durable truth stays in SQLite: the open attempt row, its fence and its incarnation. Lease age never authorizes takeover of work that can act outside the owner (S2-D3).

### 7.5 Idempotency and retry eligibility

| Command or operation | Idempotency key | Same key, same payload | Same key, changed payload |
| --- | --- | --- | --- |
| Review admission | `(owner, workspace, command_id)` plus fingerprint | Original receipt | 409 |
| Guided action | **S1:** `(owner, workspace, command_id)` in `study_review_receipts` with action `guided:<action>`, plus the existing `version + 1` replay | Current projection | 409 |
| Native check operation | `native_request_id = uuid5(NS, f"{review_id}:{revision}:check:{guidance_version}")` | Practice returns the prior event (`practice/storage.py:349-360`) | `ReviewConflict`; recorded as `refused/conflict`, never retried with a new key |
| Effect operation | `effect_attempts.operation_id` = `idempotency_key` (`effects_store.py:1660-1710`) | Original-operation lookup only | Impossible: one attempt per approval consumption |
| Offer action | Offer `version` | Conflict-free repeat | 409 |

Retry eligibility is a function of the failure class (§8.6), not of the attempt count alone.

| Failure class | Automatic retry? | Learner retry? | Notes |
| --- | --- | --- | --- |
| `provider_unavailable` with the call known to have ended | Yes, next claim, up to 3 attempts | Yes | Each attempt reserves again |
| `provider_unavailable` with the call possibly in flight | No new attempt until the lease lapses | After lease lapse | Usage stays `held` |
| `verification_failed` | Yes, up to 3 | Yes | |
| `access_changed`, `source_withdrawn` | No | Only after access returns, or never for withdrawal | `blocked` |
| `budget_exhausted` | No | After the allowance renews | |
| `capability_missing` | No | No | Typed refusal (§8.6) |
| `native_conflict` (native operation) | No | No; shown as "Practice changed this question" | |
| Effect outcome `unknown` | **Never** | Never resend; lookup only | R6 §4a-5 |

### 7.6 Stop requested versus stop confirmed

A stop is two facts. The UI shows both (R6 §5 "Fenced vs stop confirmed").

1. **Stop requested** commits at once. The record moves to `stopping` (study review) or the parent to `cancelled` (after S2) with a control record `stop_requested`. No new step can start: the attempt is fenced.
2. **Stop confirmed** is recorded only when every in-flight step has provably ended. For the owner-hosted executor that means the provider call returned or was cancelled locally *and* the HTTP client confirmed the connection closed (`known_ended`). If the lease lapses first, the status becomes `stop_not_confirmed`, and usage stays `held`.
3. For a separate worker, confirmation requires the worker's signed `attempt_closed` report or, for a session host, a cleanup witness (§9.5). Lease expiry alone is never confirmation for work that can act outside the owner (S2-D3).

### 7.7 Restart, unreachable worker, revocation and uncertain outcomes

| Situation | Behaviour |
| --- | --- |
| API process restart (owner-hosted executor) | New incarnation. Earlier open attempts close `owner_restart`. Revisions with a draft resume at `verifying` on the next claim. Pending native operations are reconciled (§7.8). Due notices are recomputed from `due_at` and the window. No restart is an implicit resume of a *parent* (R6 §4a-3). Only the bounded attempt is re-claimed. |
| Separate worker unreachable | Its lease lapses. Owner-mediated work (planning, study review in a worker) is fenced and re-offered. Work that can act outside the owner (browser, desktop, effects) moves to `stop_not_confirmed` and needs stop evidence before replacement (S2-D3). |
| Source revoked mid-attempt | The next checkpoint's source recheck raises; the attempt closes `blocked/access_changed`. Content already drafted is withheld on read (`_exact_detail`, `study_reviews.py:515`). |
| Uncertain external outcome | Effect attempt `outcome = unknown`. The reconciliation inbox shows "Needs a check". A lookup by original operation ID runs if the adapter declares `lookup`. Nothing is resent. |

### 7.8 Sequence diagrams

**SD-1. S1 native check: submission, crash and reconciliation.** Storage is two owners: the study-review ledger and the Practice store in `chat_history.db`. No transaction spans them. Correctness comes from a pending native operation recorded first and an idempotent native write keyed by a deterministic request ID.

```mermaid
sequenceDiagram
  autonumber
  participant UI as Web (GuidedReviewPage)
  participant API as study_reviews router
  participant L as StudyReviewLedger (srdb)
  participant P as PracticeStore (chat_history.db)
  participant W as StudyReviewService loop
  UI->>API: POST /{id}/guided {command_id, revision, version, action: check, answer}
  API->>API: native access proof, pilot membership, source recheck
  API->>L: tx1 guided_action(check) writes receipt, phase submitted, outcome row pending(native_request_id, answer, entry_id, entry_version)
  L-->>API: committed
  API->>P: review(entry_id, native_request_id, entry_version, rating, answer, origin)
  Note over API,P: Practice re-checks objective answers and forces again if incorrect
  alt Practice recorded
    P-->>API: event (rating, outcome)
    API->>L: tx2 outcome recorded, phase checked, notice acknowledged
    API-->>UI: projection with reference and "Recorded in Practice"
  else process dies after tx1
    Note over W,L: on restart or next 2 s poll W lists outcome rows still pending
    W->>P: review(same native_request_id, same payload)
    P-->>W: prior event or new event (idempotent)
    W->>L: tx2 outcome recorded, phase checked
  else Practice conflict (entry changed)
    P-->>API: ReviewConflict
    API->>L: tx2 outcome refused(native_conflict), phase checked, label "not recorded"
  end
  UI->>API: GET /{id}/guided after reconnect
  API->>L: read projection (pending shows "Saving to Practice")
```

**SD-2. Study-review attempt: lease renewal and a crash after the provider accepted the model request.**

```mermaid
sequenceDiagram
  autonumber
  participant L as StudyReviewLedger
  participant X as Owner-hosted executor
  participant H as PinnedCompletion adapter
  participant M as Model provider
  participant UI as Web (Inbox, Continue)
  X->>L: claim (attempt row, lease 180 s, incarnation k)
  X->>L: checkpoint reading, reserve draft tokens (3072)
  X->>H: complete(pinned profile, passages, no tools)
  H->>M: request (timeout 65 s, max_retries 0)
  loop every 60 s while the stage runs
    X->>L: renew(lease_id) where lease still live
  end
  Note over M: provider accepts and bills, then the API process dies
  Note over L: attempt open, usage reserved and unsettled
  X->>L: restart as incarnation k+1, close_restart_attempts(k)
  L->>L: attempt closed owner_restart, usage held (unknown), revision back to claimable
  X->>L: claim again (attempt 2), phase reading because no draft was saved
  X->>H: complete again (cost metered for attempt 2)
  H->>M: request
  M-->>H: completion with usage
  X->>L: settle usage, checkpoint draft, phase verifying
  X->>L: verify stage, finish ready
  UI->>L: Inbox Ready, Continue shows result
  Note over UI: usage panel shows attempt 1 held (unknown) and attempt 2 settled
```

**SD-3. Exact effect: approve-and-run, crash after provider acceptance, reconciliation.** This is the S4-D1 guarded flow, unchanged, with a real adapter from S5. The diagram shows who reconciles.

```mermaid
sequenceDiagram
  autonumber
  participant UI as Web (exact review)
  participant API as effects router
  participant E as EffectsOwner under G
  participant DB as Canonical ledger
  participant D as TrustedDispatcher
  participant PR as Provider
  UI->>API: approve {action digest, versions, command_id} via native-responsibility-http-v1
  API->>E: approve-and-run
  E->>E: acquire G, recheck principal, audience, versions, expiry
  E->>DB: tx consume approval, reserve worst case, insert attempt(operation_id, outcome unknown)
  DB-->>E: committed
  E->>D: dispatch(operation_id) still under G, outside any transaction
  D->>PR: send with idempotency key = operation_id
  PR-->>D: accepted
  Note over E,DB: process dies before the outcome is written
  E->>DB: restart: open preparations closed, approved approvals to needs_fresh_review, attempt stays unknown
  UI->>API: Inbox shows Needs a check
  E->>D: lookup(original operation_id) if the adapter declares lookup
  D->>PR: query by idempotency key
  PR-->>D: found, succeeded
  E->>DB: tx outcome succeeded, evidence provider-confirmed, settle usage
  Note over E: no resend at any point. Without lookup the attempt stays unknown for owner reconciliation.
```

### 7.9 Transaction boundaries and delivery guarantees

| Step | Transaction | Guarantee |
| --- | --- | --- |
| Admission | One ledger transaction: receipt, record, revision, queued state | Exactly one admission per `(owner, workspace, command_id)` |
| Claim | One transaction: attempt row plus revision update | At most one live attempt per revision |
| Checkpoint, renew, settle, finish | One fenced transaction each | Stale holders cannot write |
| Provider call | **No** transaction open (R6 §4a-5) | At least once per attempt; cost metered per attempt |
| Native check | tx1 (ledger) → native write (Practice, its own `BEGIN IMMEDIATE`) → tx2 (ledger) | Exactly one Practice event per `native_request_id`; eventual `checked` state through reconciliation |
| Notice release | One transaction per notice: state plus daily allowance | At most one `available` notice per `(review, revision, check)`; at most one per account per local day |
| Projection to UI (Continue, Inbox, SSE after S2) | Read-only | At least once, ordered by cursor where a feed exists; every read rechecks access |
| Effect dispatch | Ledger transaction ends before the network call, under `G` | At most one dispatch per approval consumption; `unknown` when unconfirmed |

---

## 8. Domain 4: harness engineering

### 8.1 Separation of concerns

The harness runs a model and its tools for one attempt. It does not decide what work exists, who may do it, when it runs, or whether an effect may happen. Those belong to the work owner, the access adapter, the occurrence engine and the effects owner. The harness receives an `AttemptContext` built outside it and returns typed events and outputs.

### 8.2 Adapter contract

```python
# deeptutor/core/harness.py  (new; protocols and values only, so core-purity holds)
from dataclasses import dataclass
from typing import AsyncIterator, Literal, Protocol

ToolAuthority = Literal["server_registry", "harness_native"]
CheckpointMode = Literal["none", "app_state", "native"]
ContinuationMode = Literal["none", "replan_from_checkpoint", "native_session"]
ToolClass = Literal["read", "propose", "generate", "act"]

@dataclass(frozen=True)
class HarnessCapabilities:
    adapter_id: str                      # "pinned_completion", "aven_loop", "remote_worker", "simulated"
    adapter_version: str
    models: tuple[str, ...]              # validated at save and at dispatch
    tool_authority: ToolAuthority
    tool_classes: frozenset[ToolClass]   # the most the adapter can exercise
    deferred_tools: bool
    events: Literal["normalized_seq"]    # monotonic seq required for unattended use
    usage: Literal["required", "best_effort", "none"]
    output_evidence: Literal["typed", "prose"]
    checkpoint: CheckpointMode
    continuation: frozenset[ContinuationMode]
    cancel: Literal["confirmed", "requested_only"]
    human_input_wait: Literal["durable", "none"]
    effect_mediation: Literal["aven_effects", "none"]

@dataclass(frozen=True)
class AttemptContext:
    attempt_id: str
    fence: int
    work_kind: str
    model_profile_id: str
    learner_view_pin: str                # digest only; passages travel in `inputs`
    inputs: tuple[dict, ...]             # pinned passages, criteria, prior checkpoint
    tool_allowlist: tuple[str, ...]      # already intersected with the unattended profile
    deadline_at: float
    max_output_tokens: int

@dataclass(frozen=True)
class HarnessEvent:
    seq: int
    kind: Literal["text_delta", "tool_call", "tool_result", "checkpoint", "usage", "waiting_input", "error", "done"]
    payload: dict

class HarnessAdapter(Protocol):
    def capabilities(self) -> HarnessCapabilities: ...
    def run(self, ctx: AttemptContext) -> AsyncIterator[HarnessEvent]: ...
    async def cancel(self, attempt_id: str) -> Literal["confirmed", "requested", "unknown"]: ...
    async def resume(self, ctx: AttemptContext, mode: ContinuationMode, checkpoint: dict | None) -> AsyncIterator[HarnessEvent]: ...
```

### 8.3 Implementations

| Adapter | Module | Capabilities | Allowed use |
| --- | --- | --- | --- |
| `pinned_completion` | `deeptutor/app/harness/pinned_completion.py`, wrapping `TurnEngine.complete_private_study_review` (`runtime/turn_engine.py:34-56`) | One model, no tools, usage `required`, output `typed` (validated JSON), checkpoint `app_state` (the owner saves stage output), continuation `replan_from_checkpoint`, cancel `confirmed` via `known_ended` | Unattended, owner-hosted. The only adapter S1 uses. |
| `aven_loop` | `deeptutor/app/harness/aven_loop.py`, wrapping `run_agentic_loop` (`runtime/agentic/loop.py:84,178`) through `TurnApplicationService` | Server tool registry, deferred tools (`scoped_registry.py:105`), usage `best_effort`, checkpoint `none` | **Attended only.** Unattended use waits for `app_state` checkpoints (S4). |
| `remote_worker` | `deeptutor/app/harness/remote_worker.py` with the signed listener (`api/responsibility_worker_listener.py`) | Declared by the enrolled worker; the owner verifies it against the enrollment record | Separate-worker tier, S4 |
| `simulated` | `deeptutor/testing/harness_fixture.py` | Deterministic, scripted | Parity tests only. It must not be importable from production modules; an `.importlinter` contract is added (R5 G6). |

### 8.4 Continuation modes and portability limits

- `none`: a lost attempt fails and the learner starts again. This is today's chat-turn semantics.
- `replan_from_checkpoint`: a new attempt starts from the last owner-accepted checkpoint with a fresh run ID, the original inputs and saved answers. The model loop is never resumed (F3). This is the only unattended mode before S4.
- `native_session(generation)`: an external harness resumes its own session. The session pointer is qualified by a dispatch generation, so a late event from an old harness cannot overwrite it (F17). It is allowed for specialist delegation only after an L3 qualification run for that adapter version.

**Portability limits.** A harness-native tool registry cannot be governed by AVEN's tool whitelist or learning policy. A harness with `tool_authority = harness_native` is therefore never eligible for a learner's unattended work, and is eligible for adults only inside an isolated placement (P3–P5) with `effect_mediation = aven_effects` (F22).

### 8.5 Tool authority and where policy is enforced

| Tool (always-on today, `tool_composition.py:266-276`) | Class | Interactive enforcement today | Unattended profile |
| --- | --- | --- | --- |
| `learning_status` | read | Builtin whitelist | Allowed |
| `web_fetch` | read with egress | Builtin whitelist; blanked for learning-policy request tools | Separate worker with an egress allow-list only |
| `github` | read, possibly act | Builtin whitelist | Not allowed |
| `ask_user` | durable human input | Process-local waiter | Replaced by a durable `waiting_input` blocker (F10) |
| `write_memory` | act on memory | Builtin whitelist (R8 M-6: no learner gate found) | **Propose only**, to the D11 owner (OD-11) |
| `learning_update` | act on journal | Builtin whitelist | Propose only (OD-11) |
| `cron` | act: creates an ungoverned schedule | Builtin whitelist | **Never.** Removed from learning-policy accounts and from Coworker sends in S1 (OD-7). |
| Effects catalogue (`message.send`, `document.update`) | act | Effects owner under `G` with exact approval | Only through the effects owner |

Policy enforcement points, in order: (1) `apply_learning_policy` for learning accounts (`multi_user/learning_access.py:69-95`). (2) `allowed_optional_tools` intersection in the preparer, "the single enforcement point for every capability's turn" (`turns/request_preparer.py:571-598`). (3) For unattended work, a new `UnattendedToolProfile` intersection in `deeptutor/app/work_executor.py` (S2). It allows only read, propose and generate. (4) Act-class tools reach the outside world only through the effects owner and `TrustedDispatcher` (`effects_dispatcher.py:66-143`). R8 found that `apply_learning_policy` blanks *requested* tools while the always-on mounts are gated only by the builtin whitelist. S1 verifies whether learning accounts receive `write_memory`, `learning_update` and `cron`, and if so removes them (§15.3).

### 8.6 Failure classification, missing capabilities and observability

Failure classes: `access_changed`, `source_withdrawn`, `provider_unavailable` (with `known_ended` true or false), `verification_failed`, `budget_exhausted`, `capability_missing`, `timeout`, `stop_requested`, `native_conflict`, `internal`. Every attempt closes with exactly one class, which drives retry eligibility (§7.5) and the learner-facing message.

**A missing capability** produces a typed refusal before the claim. `WorkKindRegistry.requirements(kind)` lists the needed capabilities, the owner compares them with `adapter.capabilities()`, and a mismatch refuses dispatch with `capability_missing:<name>`. The work is offered as attended-only where that makes sense. This mirrors `computer_runtime.missing_capabilities()` (`computer_runtime.py:33-34`).

**Observability.** Each attempt emits structured log records with `attempt_id`, `work_kind`, `adapter_id@version`, `model_profile_id`, `fence`, `incarnation`, stage, duration, reserved and settled tokens, and failure class. Learner content never appears in logs. Metrics: attempts started, closed by class, stage latency, renewals, lost leases, held usage, notices released by reason, native operations pending for more than 60 s.

### 8.7 Parity tests

One conformance suite, `tests/harness/test_adapter_conformance.py`, runs against every adapter: the simulated adapter on every run, `pinned_completion` with the fixture model in CI, and with the live model in the opt-in live suite (`test_study_review_live.py` pattern). It checks event `seq` monotonicity, usage reported or `unknown`, cancel semantics, typed output validation, refusal on a missing capability, and that no adapter writes to storage. A local, remote and simulated run of the same work kind must produce the same owner-visible transitions for the same scripted model output.

### 8.8 Module placement and layering

Every proposed module was placed against `.importlinter` and `scripts/check_architecture.py`, which reported `Architecture boundaries: OK` at `06cadbd` [test-run].

| Module (new unless noted) | Layer | Imports allowed by the contracts | Constraint it respects |
| --- | --- | --- | --- |
| `deeptutor/core/learner_view.py`, `core/harness.py`, `core/placement.py`, `core/effects.py` | core | stdlib and `deeptutor.core` only | `core-purity`: core holds values and protocols only |
| `deeptutor/services/responsibility/study_review_ledger.py` (extended) | domain | `sqlite3` | Only this module and `ledger.py` may import `sqlite3` in the package (`check_architecture.py:258-266`) |
| `deeptutor/services/responsibility/study_review_checks.py` | domain | stdlib, `core` | Pure; no `sqlite3`, no learning or practice imports, no effect executors (`responsibility-tracking-boundary`) |
| `deeptutor/services/practice/storage.py` (extended) | domain | unchanged | The native owner keeps its own store |
| `deeptutor/multi_user/entitlements.py` | domain | `sqlite3`, `multi_user` | `no-api-backimports`; read by `app/container.py` |
| `deeptutor/app/study_review_checks.py`, `app/learner_view.py`, `app/work_executor.py`, `app/harness/*` | application | services, runtime (`turn_engine`), learning, multi_user | `app-adapter-direction`: never imports `api`; never touches `_ledger` or `_conn` attributes; reaches ledgers only through `owner.study_review_ledger()` or the owner port |
| `deeptutor/api/routers/study_reviews.py`, `continue_targets.py` (extended) | adapter | app, services | Unchanged pattern |
| `deeptutor/testing/harness_fixture.py` | test support | anything | A new `.importlinter` forbidden contract: no production package imports `deeptutor.testing` or `deeptutor.u2_fixture` (closes R5 G6 once the existing imports move) |
| `deeptutor/services/classroom/` (S3) | domain | `sqlite3`, `multi_user` | Not under `services.responsibility`; shares are effects through the effects owner |
| Worker-side code for P3–P6 (S4–S6) | `deeptutor/workers/*` | stdlib allowlist only | `worker-isolation`; talks to the owner only over the signed wire |

---
## 9. Domain 5: remote worker, browser and computer placement

### 9.1 Placement classes

| Class | Host | Provisioned by | Trust domain of secrets and session state | Network scope | Allowed work | Status at `d5c45ac` |
| --- | --- | --- | --- | --- | --- | --- |
| P0 Local developer | Developer machine, auth disabled | Developer | Developer's own | Unrestricted | Attended development only. No durable work, because Continue and all pilots refuse when auth is disabled (`continue_targets.py:76-79`). | Exists |
| P1 Owner-hosted executor | Inside the API process | Operator | AVEN owner process: model credentials only | Model provider egress only | Model-only work kinds with `pinned_completion` | Exists for study review (`study_review.py:333-335`); needs OD-2 |
| P2 Local separate worker | Same host, separate process | Operator | Worker process with its HMAC secret | None by default; stdlib only (`worker-isolation`) | Owner-mediated fixture work today | Exists (fixture) |
| P3 Managed remote worker | Separate host or VM, operator pool | Operator | Worker supervisor; per-attempt sandbox | Per-work-kind egress allow-list through a proxy (F20) | Tool-using work kinds, specialist delegation | S4 |
| P4 Isolated browser session | P3 host, one browser per attempt | Operator | Session runtime: profile, cookies, downloads. Never sent to the owner or the model. | Allow-listed origins | Authorized study and classroom browsing tasks | S6 (Linux); Windows fixture only today |
| P5 Isolated desktop | P3 host, one desktop per attempt | Operator | Session runtime | Allow-listed | Authorized file and app tasks | S6 |
| P6 Paired personal device | The learner's own computer | The account holder | The device: local files, local sign-ins | The device's own | Watch, take over, run a local helper on authorized folders | S6, after an enrollment decision |

A session's browser profile is **per attempt** in the first browser slice. Persistent profiles carry learner session state across tasks, which is a shared-device and credential risk for minors (E22, F20 defer).

### 9.2 Enrollment, revocation and model-blind authentication

```python
# deeptutor/core/placement.py  (new; values only)
@dataclass(frozen=True)
class WorkerEnrollment:
    worker_id: str
    placement_class: Literal["P2", "P3", "P4", "P5", "P6"]
    public_key: bytes                 # Ed25519; the owner never holds the private key
    capabilities_digest: str          # digest of the declared HarnessCapabilities plus sandbox features
    account_id: str | None            # None for an operator pool; set for a paired device (P6)
    workspace_ids: tuple[str, ...]    # P6 only: folders and workspaces the holder bound
    issued_by: str                    # operator or account holder
    issued_at: float
    expires_at: float
    generation: int                   # bumps on every re-enrollment; old generation fenced
    revoked_at: float | None
```

Table `worker_enrollments` in the canonical ledger: primary key `worker_id`; `UNIQUE(worker_id, generation)`; a revoked or expired row refuses every command. The owner remains the only storage holder (R6 §4a-6). Workers send signed commands; they never poll storage.

- **Account-bound enrollment (P6).** The account holder starts pairing on the native web surface with a fresh native session. That surface shows a short code, and the device presents it with its public key. The owner records the enrollment with the account and the chosen workspaces. Device credentials remain unable to approve effects or admit work, as today (`container.py:59-62`). A paired device can execute and stream; it cannot authorize.
- **Revocation** is one owner command. It sets `revoked_at`, bumps `generation`, fences every open attempt on that worker as `stop_requested`, and refuses the next signed command. For P4–P6 it also starts cleanup verification (§9.5).
- **Model-blind authentication.** Worker keys, provider credentials and session cookies live in the worker supervisor or the session runtime. The model sees opaque handles, for example `browser_session:<id>`. A sign-in is a typed durable wait answered on the native surface, and the credential value never enters chat, prompts or logs (E23). Tool outputs that could carry a secret, such as page HTML containing a token, are filtered by the supervisor before they reach the harness.

### 9.3 Artifact transfer

A worker uploads an artifact with a signed `artifact_put {attempt_id, fence, digest, size, media_type, source_refs}`. The owner checks the fence and the size limit, stores the bytes under custody, and links them to the attempt as `produced`. A mechanical check (schema, citation validation as in study review) adds `mechanically_checked`. A download link is short-lived and **rechecks the current grant when served**. A link never carries input authority (F19, R2 C3).

### 9.4 Watch, request takeover, verified human control, handback, stop, lost contact

The studies show takeover only as a client affordance. OpenFuse and Superbot make no server call and keep no ownership record (F9, R2 §3.2, U4, U8). AVEN's computer store already moves a run to `owner_control` on the server through a stop of the agent (`computer_store.py:317-333`). The target generalizes that to any session placement.

```mermaid
stateDiagram-v2
  [*] --> agent_control: attempt starts, agent holds input
  agent_control --> takeover_requested: owner requests takeover (native proof)
  takeover_requested --> owner_control: agent input fenced and stop confirmed, control interval opened
  takeover_requested --> stop_not_confirmed: agent stop not confirmed before deadline
  owner_control --> handback_requested: owner hands back
  handback_requested --> agent_control: new attempt, replan from checkpoint, control interval closed
  owner_control --> stopping: owner stops
  agent_control --> stopping: owner stops
  stopping --> cleanup_verified: process stop and profile cleanup witnessed
  stopping --> cleanup_required: witness missing
  agent_control --> contact_lost: host heartbeat missed
  owner_control --> contact_lost: host heartbeat missed
  contact_lost --> cleanup_required: host returns, state unverified
  contact_lost --> stopping: owner stops while lost
  cleanup_verified --> [*]
  cleanup_required --> cleanup_verified: operator or host re-verifies
```

| State | Keyboard | Pointer | Terminal | Agent tool input | What the UI may claim |
| --- | --- | --- | --- | --- | --- |
| `agent_control` | none for humans; view only | none for humans | agent only | yes | "AVEN is working. You are watching." |
| `takeover_requested` | none | none | none | **fenced**; in-flight step may finish | "Taking over… waiting for AVEN to stop" |
| `owner_control` | verified owner only | verified owner only | verified owner only | none | "You are in control" plus the control interval start time |
| `handback_requested` | none | none | none | none until the new attempt starts | "Handing back…" |
| `stopping` | none | none | none | fenced | "Stopping…" |
| `contact_lost` | none | none | none | unknown, treated as possibly running | "Contact lost at 14:02. Last screen shown is not live." |
| `stop_not_confirmed`, `cleanup_required` | none | none | none | unknown | "Stop not confirmed" with remediation |

"Verified human control" requires three things recorded on the server: the agent's input channel closed with stop confirmed, the controlling viewer authenticated with a native proof for the owning account (not a device credential, not a signed link), and a control interval row opened. A screenshot or a live stream proves none of these (R2 §3.2). Work done during a control interval is attributed to the human. Learning evidence from that interval counts as unaided only if the agent provably did not act, which the interval establishes (R2 C4).

### 9.5 Verified cleanup

A stop is complete when the supervisor reports a witness: process tree ended, the per-attempt profile and download directories removed (their listing digest equals the empty-directory digest), and temporary credentials revoked at the session runtime. A missing witness leaves `cleanup_required` with the computer model's existing reasons `process_stop_unconfirmed` and `profile_cleanup_unconfirmed` (`computer_models.py:56-61`). A placement with `cleanup_required` admits no new attempt.

### 9.6 Validation with isolated fixtures

S6 qualifies P4 on Linux with a fixture origin server, a fixture browser image and synthetic accounts. The cases are: takeover with a concurrent agent step that must be refused, handback starting a fresh attempt, host kill during `owner_control` producing `contact_lost` then `cleanup_required`, revocation during `agent_control`, and download links refused after membership change. The Windows AppContainer worksheet (N8/N9) stays the reference fixture until then.

---

## 10. Domain 6: reviews, effects, costs and messages

### 10.1 Read, draft, stage and apply

| Kind | Meaning | Authority | Example |
| --- | --- | --- | --- |
| Read | Observe authorized sources without changing them | Current access to the source | Offer scan; source pin; reading a course feed |
| Draft | Produce content in the requester's own private space | The admitted work item | Study review result; a teacher's worksheet draft |
| Stage | Prepare an exact action for a named audience without performing it | The work item plus a staging record | "Share worksheet v3 with Class 7B (roster v12)" waiting for approval |
| Apply | Perform the action | Exact approval by the required principal, consumed once under `G` | Publishing the worksheet to the class; sending a reminder email |

A **native operation** that records the learner's own answer in their own Practice store (S1) is an apply on the platform, but its authority is the learner's own submission in their own workspace. It needs no separate approval, in the same way that answering a Practice question needs none.

### 10.2 The reviewable action

```python
# deeptutor/core/effects.py  (new value type; the effects owner keeps its tables)
@dataclass(frozen=True)
class ReviewableAction:
    action_id: str
    generation: int
    operation: str                       # "classroom.share_artifact", "message.send", ...
    payload_digest: str                  # sha256 over the canonical payload
    target: str                          # provider target or AVEN resource id
    target_version: str                  # ETag or resource revision (F5 targetVersion)
    audience: tuple[str, ...]            # principals or a roster id plus its version
    audience_version: str
    requesting_principal: str
    required_principal_role: Literal["self", "guardian", "teacher", "institution_admin"]
    policy_version: str
    parent_scope_version: int
    control_version: int
    permission_version: int
    surface: Literal["native-responsibility-http-v1"]
    expires_at: float                    # five minutes from presentation (S4-D2)
```

The approval binds every field above. A change to any of them invalidates the approval (`needs_fresh_review`). `required_principal_role` is new. For a minor, an action with an audience beyond the learner requires a guardian or a teacher, so a learner's valid tap on Approve is not authorization (R2 C2). There is no "allow always" for minors or class audiences (E8, R1 C4).

**Downstream grant changes.** A grant, roster, consent or scope change that touches a staged or approved action invalidates it at once under `G`. Approved-but-unconsumed approvals move to `needs_fresh_review`. **Duplicate requests** with the same command ID return the original disposition. A second presentation of the same action generation reuses the one live approval (only one live approval per action, R5 §1.5).

### 10.3 Worked examples

**Example 1: a teacher shares a differentiated worksheet (S3).**

1. A teacher in Class 7B asks AVEN to prepare three versions of a fractions worksheet from the assigned chapter. This is a draft work item in the **teacher's** workspace, a `generate` work kind, reading only the class's assigned materials at their pinned versions.
2. The result is three artifacts with `produced` and `mechanically_checked` assurance. The teacher edits version B and marks the set `human_accepted`.
3. The teacher chooses "Share with 7B, group Support". This stages `classroom.share_artifact {artifact_id, artifact_digest, class_id, group_id, roster_version, due_at}` with `required_principal_role = teacher`.
4. The exact review card shows the payload digest, the audience as named students with the roster version, the due date and the expiry. The teacher approves on the native web surface.
5. The effects owner, under `G`, rechecks the teacher's class membership, the roster version and the artifact digest, consumes the approval, and dispatches. The provider here is AVEN's own classroom store, so the operation is an internal adapter with `lookup` support.
6. The receipt is platform-verifiable: the classroom store's row for `operation_id`. Learners see the worksheet in their assigned list. If a student leaves the group later, the share does not follow them, because reads recheck the roster. Withdrawing the share tombstones it and revokes downloads.

**Example 2: a learner saves a study artifact (S2).**

1. From a ready review, the learner chooses "Save to my notebook".
2. The UI first fetches any existing receipt for the command ID (E9 "read the receipt first, then decide").
3. The owner records a native operation keyed `save:<review_id>:<revision>` into the notebook owner. It is private to the learner's workspace, so no approval is needed.
4. A retry after a dropped response returns the same saved entry. If the review's source is withdrawn later, the saved copy is marked `custody: derived` with a withdrawal banner. It is not silently deleted, because the learner owns their notebook. This is the G9 custody distinction.

**Example 3: an opted-in reminder.**

- *S1, in-app.* The learner ticks "Remind me in AVEN" when the check is scheduled. At `due_at` inside the learner's window, the due notice becomes `available`. The Inbox count and the Continue chip appear on every device at next open. This is platform-verifiable: the notice row and its acknowledgment.
- *S5, external.* The learner adds a verified self-delivery channel, such as an email address confirmed by a link. A standing request "remind me of due checks by email, at most one a day, not after 20:00" needs an owner decision. S4-D2 requires exact approval for every send and forbids standing autonomous mutation. A self-addressed notice to a verified self channel is proposed as a distinct operation class, `notice.deliver_self`, under a D09 standing grant (OD-9). It goes through an outbox (E19): reauthorize before send, `running` found after restart becomes `unknown`, no blind retry. The provider can verify only acceptance (for example an SMTP 250 or a push service 201). Delivery to the person is not verifiable.

### 10.4 What can be verified, and where

| Claim | Provider | Host (AVEN process) | Platform (AVEN records) |
| --- | --- | --- | --- |
| Model call happened and cost N tokens | Provider usage response | Settled usage row | `study_review_usage`, later usage legs |
| Model call happened when the process died mid-call | Provider billing only | Not knowable | Usage `held` (unknown) |
| External message accepted | Acceptance response, lookup by idempotency key | Attempt outcome | Effect evidence row |
| External message read by a person | Not verifiable | Not verifiable | Never claimed |
| Worksheet visible to a student | n/a | Store row | Share row plus the read-time roster check |
| Due notice shown | n/a | n/a | `available_at`, `acknowledged_at` |
| Check recorded in Practice | n/a | Practice event row | Outcome link `recorded` |
| Human was in control | n/a | Supervisor control report | Control interval row (§9.4) |

### 10.5 Budgets, costs and the three meters

Today three meters are disjoint. `llm_calls` meters interactive Chat (`services/llm/usage_ledger.py:58`). The responsibility ledger meters fixture units and effect charges (`accounting.py`, `effects_schema.py:173-198`). `study_review_usage` meters real output tokens (`study_review_ledger.py:116-127`). Nothing rolls up by payer, run or parent (R5 G8).

**Decision proposed: unify reporting and ceilings, not storage** (OD-17).

- Every meter emits a common usage leg: `{payer_id, account_id, workspace_id, work_ref, attempt_ref, meter, unit, reserved, settled, certainty ∈ settled|held|unknown, at}`. A read model joins the legs for the usage panel and the operator report.
- Ceilings are enforced by the owner that reserves, with atomic worst-case reservation (D10). S1 keeps the existing bound: at most 3 attempts × 2 stages × 3,072 reserved output tokens per review (`study_review_ledger.py:116-127`), reported beside chat usage. S2 moves the reservation to the payer ceiling when the domain folds.
- Attended chat usage is reported beside unattended usage but is not charged to agent ceilings until an owner decides otherwise. Mixing them would let a long tutoring session block a learner's scheduled review.
- Money stays "pricing unavailable" until a price table has an owner. Tokens are shown as tokens.

### 10.6 Messages and notices

A **notice** is not a chat message and not a delivery. It has its own identity, state and acknowledgment. Read is not acknowledgment (R6 §5). In S1 the only notices are due notices. The N6 occurrence notices join them in S2. A **delivery** is an effect to an external channel (S5). A **chat message** from AVEN appears only as an agent-initiated turn with an origin label (§7.2), from S2.

There is no single "living thread". OpenDuet's README claims one, but its source maps topics to separate channels (R1 §3.3). AVEN's cross-device thread is Continue plus the Work and Inbox projections, keyed by exact record identities.

---
## 11. Domain 7: continuity, UI and accessibility

### 11.1 Eight questions every work surface answers

| Question | Element | Source of truth |
| --- | --- | --- |
| Why did this appear? | A "Why" line rendered from the server's `why` record (§6.4) | Offer, notice or occurrence row |
| What did it use? | "Based on" list of source references with their dates, for example "Practice question from Mon 18 Nov; your answer on Sun" | Pin plus `SourceRef`s |
| What will it do? | A plain statement of the work kind's output and any effect, for example "Prepares a review. Sends nothing." | Work kind contract |
| Whose workspace is it in? | Workspace name and, for class items, the class and the teacher | Record `(account, workspace)`; classroom record from S3 |
| What is working? | Status with freshness: "Preparing… updated 20 s ago". When freshness lapses: "Last seen working at 14:02. Status unknown." (D02) | Attempt row and lease expiry |
| What needs a decision? | Inbox Decisions; the item's primary action | Blockers `owner_review`, `needs_decision`; pending approvals |
| What is safely stopped? | "Stopping…", "Stop not confirmed", "Cancelled" | Control record and stop confirmation |
| How do I reopen the same result? | A Continue entry and a stable link carrying the exact `revision` | Continue places; exact revision routes |

Two stop controls stay distinct and are labelled differently (F24): "Stop reply" ends an attended chat turn (`app/service.py:518-541`), and "Cancel work item" or "Stop review" requests a stop on durable work. Stopping a reply never cancels work that the reply proposed.

### 11.2 Mapping to AVEN surfaces

| Surface | Role in the personal agent | S1 change | Later |
| --- | --- | --- | --- |
| Chat | Attended tutoring stays primary and unchanged. The Coworker panel proposes work through the draft handoff. | The Coworker "Scheduled task saved" notice is relabelled "Saved as a scheduled chat job (not a work item)", and the cron tool is not mounted for Coworker sends (OD-7) | Agent-initiated turns with an origin label (S2) |
| Continue | Cross-device re-entry: at most three items, due checks first, cues hidden | A due check shows the notice state, "Saving to Practice…" while the native operation is pending, and "You practised this in Practice on …" when superseded | Standing-request results (S2) |
| Study Suggestions | Optional offers with a why line and controls | No change | `learner_claim` suppression and the "also mark in Mastery" step (S2) |
| Practice | Native item, grade and schedule | Practice history labels a check: "Check after guided review · no hints available · 12 h after review" | Teacher-assigned practice sets (S3) |
| Mastery | Native objectives, evidence, stage | No change | Linked retention checks shown as "retention check, not mastery" (S2) |
| Reading | Sources and positions | No change | Assigned materials, withdrawal propagation (S3) |
| Work (`/responsibilities`) | Work items, study reviews, guided review | Check view for native binding, the "Remind me in AVEN" toggle with window, outcome state | Executable parents, standing requests, specialist runs, session viewer |
| Inbox | Decisions, Results ("Ready"), reconciliation | A new **"Due checks"** section. The existing "Needs a check" label means effect reconciliation (R6 §3a), so due learning checks must not reuse it. | Notices from standing requests |
| History | Search across past work (A4) | No change | Outcome timeline per objective (S2) |
| Teacher surfaces | None today. The guardian report shows no learner evidence (R4 §7). | None | Class workspace, assignment authoring, permitted evidence view (S3); entitlement panel for guardians (S3) |

**New interactions, and why each is justified.** (1) The remind toggle on scheduling, because notice consent must be explicit per check and cannot be inferred from Study Suggestions consent, which covers a different thing. (2) The "Due checks" Inbox section, because the existing reconciliation label would mislead. (3) The Practice origin label, because a learner must be able to tell which Practice events came from a guided check. Everything else reuses existing components: the Practice answer component, the guided page, the Continue card and the Inbox list.

### 11.3 Transport

Commands are HTTP with a client command ID. Reads are HTTP snapshots. Change feeds are SSE with an opaque cursor, as the responsibility interface already does (`responsibilities.py:377, 490-561`; R6 §4a-12). The study-review routes stay request-response in S1. Clients refetch on focus, on reconnect, and every 30 s while a due check or a pending native operation is visible. After the S2 fold, study reviews join the responsibility SSE feed.

### 11.4 Narrow screens, keyboard and accessible status

- **Narrow screens (320–767 px).** One column. Detail panes, the exact review card and the session viewer open as full-screen sheets with a visible close control. Nothing depends on a side panel. Touch targets are at least 44 × 44 px. The Superbot narrow capture shows what to avoid: a 380 px sidebar that leaves the chat unusable on a phone (R2 §3.3).
- **Keyboard.** Every action is a real button or link in tab order. The check answer field accepts Ctrl or Cmd+Enter to submit, and plain Enter inserts a newline. After submission, focus moves to the comparison heading. Escape closes sheets and returns focus to the control that opened them. There are no hover-only controls.
- **Status announcements.** One `aria-live="polite"` region per page announces state changes ("Saving to Practice", "Recorded in Practice: Good, next due Friday", "Check scheduled for Tue 07:05"). `assertive` is reserved for "Stop not confirmed", an approval expiring in under 30 s, and lost contact with a session. Streaming text is never announced token by token.

### 11.5 Stale actions, interrupted connectivity, saved decisions and temporary presence

- **Stale actions.** Every command carries its expected version. A 409 refetches and explains: "This check was submitted on another device at 08:14." The stale control is replaced, not merely disabled.
- **Interrupted connectivity.** The client persists the command ID with the draft answer in `sessionStorage`, keyed by review and revision (F1). After reconnecting it first looks up the receipt (`GET /api/study-reviews/commands/{command_id}`) and shows "Check saved result" before it offers to resubmit. It never auto-resends.
- **Availability.** A work item shows `available`, `unavailable` or `unknown` with the time of the last observation, never an animated "running" after freshness lapses (D02, R6 §4a-17).

| Saved decision (durable, cross-device) | Temporary presence (this tab only) |
| --- | --- |
| Offer disposition, preferences and consent | Which tab or section is open |
| Guided progress, check answer, remind choice | Draft answer text until submitted (kept in `sessionStorage`) |
| Notice acknowledgment | Whether the "why" disclosure is expanded |
| Work item admission, revision, owner closure | Scroll position, focus |
| Approval decision | The countdown display of an approval expiry |
| Control interval (S6) | Viewer zoom and frame rate |

---

## 12. Domain 8: learning evaluation and operations

### 12.1 Measures

| Measure | Definition | User scope | Data scope |
| --- | --- | --- | --- |
| Usefulness | Share of accepted offers whose review reached `ready` and received at least one guided answer; share of reviews closed `completed` rather than abandoned | Learner sees own counts | Per member; operator sees aggregates only |
| Relevance | `dismiss`, `wrong_topic` and `already_know` per shown offer, by source kind | Own | Aggregates with cells under 5 suppressed |
| Confidence calibration | For native checks: the optional pre-submission confidence (one tap, skippable) against the server grade. For private checks: the self-assessment against nothing, so they are reported but not used for calibration. | Own | Aggregates |
| Agency | Share of checks scheduled with a reminder; reminders stopped; offers opened natively instead of reviewed; undo and snooze use | Own | Aggregates |
| Retention | Native check result for objectively gradable items, at a delay of at least 12 h after the review | Own | Aggregates |
| Later unaided performance | The **next native Practice review** of the same entry after the check, recorded by the Practice owner without AVEN involvement. Transfer to new problems needs native objective items (S2). | Own | Aggregates, holdout comparison |

S1 can report these descriptively for a small adult pilot. It cannot support causal claims. The holdout phase gives a comparison group for the offer path only (`learning_offers.py:61-71`). Its results are reported with counts and intervals, never as percentages from fewer than 20 events.

### 12.2 Shadow measurement

- Offers already run a shadow phase that records eligibility without exposure (`test_non_visible_cohort_checks_signals_without_exposing_records`, [test-run R8]).
- S1 adds **shadow due notices**. For checks scheduled without a reminder, the loop computes when a notice *would* have become available and records only a count per day. This measures how often reminders would fire inside quiet windows before anyone is interrupted.
- S2 runs standing requests in shadow for a week before they create work. Occurrences are recorded with disposition `suppressed`, reason `shadow`.

### 12.3 Thresholds for false or distracting suggestions

Proposed defaults. The owner sets the final values under D-6.

| Signal | Threshold | Action |
| --- | --- | --- |
| Duplicate native writes (more than one Practice event per `native_request_id`) | More than 0 | Stop the slice; integrity defect |
| Any write after revocation or membership removal | More than 0 | Stop the slice |
| `wrong_topic` plus `dismiss` | Above 40 % of shown offers over 14 days, with at least 20 shown | Pause visible offers for that source kind; review signal rules |
| Due notices acknowledged | Below 20 % over at least 20 notices | Treat reminders as distracting; default the toggle off |
| Due checks submitted, of scheduled | Below 25 % over at least 20 | Re-examine the 12 h delay and the reminder copy before S2 |
| Pending native operations older than 5 minutes | Any | Page the operator |
| `stop_not_confirmed` older than 24 h | Any | Operator reconciliation |

### 12.4 SLOs and test oracles

Targets are stated as oracles that must hold on the fixture suite first (L2). The time-based numbers become pilot SLOs only after they are measured (L3).

| Property | Oracle (fixture, must hold every run) | Pilot SLO (set after measurement) |
| --- | --- | --- |
| Re-entry | From any device, Continue shows the due check with no title, source or reference cue, and the exact revision opens (`test_continue_reopens_guided_progress_and_a_due_check_without_clues` extended) | Due check visible on next open from any device, 100 % |
| Elapsed time | With a controlled clock, a notice becomes `available` within one poll (2 s) of `max(due_at, window_open)` | p95 lag under 10 s, measured |
| Duplicate effects | Kill the process after tx1, after the Practice write and after tx2: exactly one Practice event and one `recorded` link in every case | 0 duplicates |
| Stop | Cancel during a stage: `stopping`, then `cancelled` when the call ends, or `stop_not_confirmed` when the lease lapses first | Stop confirmed within 65 s plus one poll for 99 % |
| Revocation | Remove the member during each phase: no ledger write and no native operation after the removal commit; reads return the generic 404 | 0 writes after revocation |
| Cost | Reserved is at least settled for every leg; an attempt killed mid-call leaves `held`, never zero (`EffectsStore.restart` pattern) | Held usage reconciled or written off within 7 days |
| Restore | Not supported until D14. Oracle: after a cold restore of both files from one cut, `verify_outcome_links()` flags every link whose Practice event is missing and re-sends nothing. | Gate for S2 |

### 12.5 Deployment profiles

| Profile | Durable learner work | Notes |
| --- | --- | --- |
| T1a qualified: native auth, one worker, no reload, qualified SQLite and storage | **Supported** | The only profile for S1 to S3 |
| T1 auth disabled | Attended only | Continue and every pilot refuse (`continue_targets.py:76-79`) |
| T2 multi-worker with Redis | Refused | The review loop swallows `unsupported_topology` (`study_review.py:367-368`). S1 makes availability report the reason instead of failing silently. Offer scans run in every worker (R7 §2.2); S2 moves them under the leader. |
| T3 PocketBase | Refused | `container.py:46-48` |
| Docker on Linux with a bind-mounted ext4 volume | Plausible, not run | Needs one qualification run before any pilot uses it |
| Docker Desktop, macOS | Refused | Storage not in the allow-list (`config.py:110-166`) |

### 12.6 Monitoring, audits and missing dependencies

- **Monitoring.** Availability endpoints report the reason, not only a boolean. Operator metrics: attempts by failure class, lease losses, renewals, notices by state and reason, pending native operations, held usage, and source-check failures by kind.
- **Audits.** Pilot profile files are hand-written JSON today. The owner logs the digest and member count of every profile it loads. Entitlement issue and revoke events are append-only. Effects keep `effect_audit`.
- **Missing dependencies.** Practice store unreadable: the check refuses with `native_source_unavailable`, stays due, and loses nothing. Model provider down: `failed/provider_unavailable` with retry. Disk full or SQLite error: fail closed; the attempt is not marked done. Clock: all lease decisions use the owner's clock on one host, so there is no cross-host skew in T1a.

### 12.7 Rollback, backup and migrations

- **Rollback.** S1 adds `native_check: true|false` to the study-review pilot profile. Turning it off makes new schedules use the private binding. Pending native operations are still reconciled, because a submitted answer is never abandoned mid-flight. Code rollback below schema v3 needs the pre-upgrade copy (§15.2).
- **Backup.** D14 has not started (R6 §1a). Until it ships, the S1 operating rule is a cold copy of `study-reviews-v1.sqlite3` and the pilot members' `chat_history.db` taken together, with the process stopped, at pilot start, weekly and at pilot end. Restore replaces all of them from one cut and then runs `verify_outcome_links()`.
- **Migrations.** S1 has three: study-review schema v2 to v3, additive and tested like v1 to v2; Practice `outcome_json` gains an optional `origin` object with no table change; and a new, empty entitlement store. The canonical responsibility ledger does not change in S1.

### 12.8 Phase gates tied to observed evidence

| Gate | Opens | Evidence required |
| --- | --- | --- |
| G1 | S1 build | OD-1, OD-2, OD-3, OD-5, OD-6, OD-7 approved; FIRST_SLICE plan approved; baseline suites green (the R5 847 plus 622 set) |
| G2 | S1 pilot | All S1 acceptance cases pass at L2 on Linux; one live provider run on a qualified Linux host with a real pilot member reaches `ready` (closes claims audit 6.2); rollback rehearsed |
| G3 | S2 build | S1 pilot: at least 30 native checks across at least 5 members (or the owner's D-6 numbers); zero integrity violations (§12.3); D14 minimum (cold backup and restore drill) done |
| G4 | S3 (students and teachers) | OD-4 (D-5, D-13, D-14) and OD-10 approved; entitlement negative matrix passes; guardian revocation oracle passes; child-safety review of model profiles |
| G5 | S4 (remote placement, specialists) | OD-15 approved; enrollment and revocation oracles; adapter conformance at L2; one L3 remote run |
| G6 | S5 (real connectors) | OD-9 approved; per-adapter lookup qualified; outbox `unknown` path exercised |
| G7 | S6 (browser, computer, takeover) | Linux P4 fixture qualification (§9.6); cleanup witness oracle; control-interval oracle |

---
## 13. Cross-cutting lifecycles, data ownership and records

### 13.1 Lifecycle of an initiative

An initiative is one path from a native signal to a measured outcome. Each arrow is owned by exactly one owner, named in the label.

```mermaid
stateDiagram-v2
  [*] --> signal: native due state (Mastery or Practice scheduler)
  signal --> offer_proposed: offer evaluator, local rules
  offer_proposed --> offer_shown: in window, under cap, visible consent
  offer_proposed --> offer_suppressed: quiet, cap, duplicate, stale, opt_in_off, access_lost
  offer_shown --> offer_closed: dismiss, already_know, wrong_topic, stop_kind
  offer_shown --> native_practice: open (learner goes straight to Practice)
  offer_shown --> review_queued: accept, review admitted by study-review owner
  review_queued --> review_ready: executor drafts and verifies (model, reserved)
  review_queued --> review_blocked: source withdrawn or access lost
  review_ready --> guided: learner starts guided review
  guided --> check_scheduled: learner advances past last comparison
  check_scheduled --> check_due: clock (notice per learner window)
  check_due --> native_recorded: Practice owner grades and records
  check_due --> private_checked: private binding, self-assessment
  native_recorded --> later_native_review: Practice scheduler, no AVEN involvement
  later_native_review --> measured: outcome link joins both
  native_practice --> measured: holdout and open paths measured the same way
  offer_closed --> [*]
  offer_suppressed --> [*]
  review_blocked --> [*]
  private_checked --> [*]
  measured --> [*]
```

### 13.2 Lifecycle of an exact action

This is the existing effects chain (`effects_schema.py:73-230`) with the S3 principal rule added.

```mermaid
stateDiagram-v2
  [*] --> intent: effect intent under an admitted parent
  intent --> prepared: preparation by a fenced worker or the owner
  prepared --> action: exact payload, digest, generation
  action --> pending_approval: presented on native-responsibility-http-v1 to the required principal
  pending_approval --> approved: required principal approves within 5 minutes
  pending_approval --> rejected: principal rejects
  pending_approval --> expired: 5 minutes pass
  pending_approval --> invalidated: scope, control, permission, audience or roster version changes
  approved --> needs_fresh_review: owner restart before consumption
  approved --> admitted: under G, consume approval, reserve, record operation_id
  admitted --> dispatched: adapter call outside the transaction
  dispatched --> succeeded: provider confirms
  dispatched --> failed_no_effect: provider confirms no effect
  dispatched --> unknown: no confirmation (timeout, crash)
  unknown --> reconciled: lookup by original operation_id
  unknown --> unknown: no lookup capability, owner reconciliation in Inbox
  succeeded --> [*]
  failed_no_effect --> [*]
  reconciled --> [*]
  rejected --> [*]
  expired --> [*]
  invalidated --> action: new generation if the owner still wants it
  needs_fresh_review --> pending_approval
```

### 13.3 Account and workspace data-ownership matrix

Legend: **O** creates, edits and deletes; **R** reads; **P** proposes, and the owner decides; **A** approves an action; **—** no access. "Today → target" is shown where they differ.

| Record class | Student (minor, learning policy) | Independent learner (adult) | Teacher | Guardian | Institution admin |
| --- | --- | --- | --- | --- | --- |
| Private learner evidence: Mastery, Practice, Reading positions | O (native surfaces only) | O | — → R for permitted fields of rostered students, read-time roster check (S3) | — → R summary when the `view_reports` permission is granted (S3) | — → R aggregates only (S3) |
| Private learner work: offers, study reviews, guided progress, outcome links | — → O behind an entitlement (S3) | O | — | — → R status: what is enabled and when it last ran (S3) | — |
| Learner-derived summaries: journal, memory, course notes | O by model today → P to the D11 owner (OD-11) | O, with a correction route (S3) | — | — | — |
| Learner profile and accommodations | R own; edit per policy | O | — → R accommodations relevant to class work (S3) | O guardian-set fields | O institution-set fields |
| Teacher work: drafts, worksheets, prep notes | — | — | O in the teacher's workspace | — | — → R per institution policy |
| Shared classroom resources: shared worksheets, assigned materials | R as assigned | R if enrolled | O, share with **A** | R for their learner | O policy |
| Class rosters and assignments (institution-managed) | R own membership | R own membership | O within own classes (S3) | R own learner's | O |
| Policies, entitlements, consent records | R what applies to self | R | — | O issue and revoke for own learner | O |
| Work records: receipts, attempts, usage | R own | R own | R own teacher work | — | R aggregates and audit |

Two rules apply to every cell. Access is re-resolved at read time from current native records; cached projections and signed links never carry authority (R2 C3). And private learner work never becomes visible to a teacher by being moved: it is *shared* only through an explicit exact action whose audience and principal are recorded (§10.2).

### 13.4 Work, attempt, receipt and outcome schema sketch

**S1: study-review ledger, schema v3** (`deeptutor/services/responsibility/study_review_ledger.py`, the only module allowed `sqlite3` in that package besides `ledger.py`, per `scripts/check_architecture.py:258-266`). The guidance table is rebuilt in one transaction, because SQLite cannot alter a CHECK constraint.

```sql
-- rebuilt study_review_guidance (v3)
CREATE TABLE study_review_guidance (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  version INTEGER NOT NULL CHECK(version >= 1),
  binding TEXT NOT NULL DEFAULT 'private' CHECK(binding IN ('private','practice')),
  phase TEXT NOT NULL CHECK(phase IN ('question','comparison','scheduled','submitted','checked','finished')),
  position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 3),
  responses TEXT NOT NULL, due_at REAL, check_answer TEXT,
  self_assessment TEXT CHECK(self_assessment IN ('got_it','partly','not_yet')),
  remind INTEGER NOT NULL DEFAULT 0 CHECK(remind IN (0,1)),
  window_json TEXT,                          -- {"tz":"Europe/London","start":480,"end":1260}
  last_command TEXT NOT NULL, updated_at REAL NOT NULL,
  PRIMARY KEY(id, revision),
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((phase IN ('scheduled','submitted','checked')) = (due_at IS NOT NULL)),
  CHECK(binding = 'practice' OR (phase = 'checked') = (check_answer IS NOT NULL)),
  CHECK(remind = 0 OR window_json IS NOT NULL)
) STRICT;

CREATE TABLE study_review_check_outcomes (
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  native_owner TEXT NOT NULL CHECK(native_owner = 'practice'),
  native_request_id TEXT NOT NULL UNIQUE,     -- uuid5(review:revision:check:guidance_version)
  entry_id INTEGER NOT NULL, entry_version INTEGER NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','recorded','refused')),
  refusal TEXT CHECK(refusal IN ('native_conflict','native_source_unavailable','access_lost')),
  pending_answer TEXT,                        -- held only while pending, then scrubbed
  confidence INTEGER CHECK(confidence BETWEEN 1 AND 4),
  rating TEXT NOT NULL CHECK(rating IN ('again','hard','good','easy')),  -- requested while pending; Practice's recorded rating after
  correct INTEGER CHECK(correct IN (0,1)),    -- set from Practice's re-check; NULL for self-reported prose items
  aid TEXT NOT NULL DEFAULT 'none' CHECK(aid = 'none'),
  exposure TEXT NOT NULL DEFAULT 'reviewed_reference',
  delay_seconds REAL NOT NULL CHECK(delay_seconds >= 43200),
  preceded_by_native INTEGER NOT NULL DEFAULT 0 CHECK(preceded_by_native IN (0,1)),
  offer_id TEXT, offer_version INTEGER, signal_revision TEXT,  -- copied from the pin before retirement scrubs it
  created_at REAL NOT NULL, recorded_at REAL, retain_until REAL NOT NULL,
  PRIMARY KEY(id, revision),                  -- one check per review revision
  FOREIGN KEY(id, revision) REFERENCES study_review_revisions(id, revision),
  CHECK((state = 'pending') = (pending_answer IS NOT NULL)),
  CHECK((state = 'refused') = (refusal IS NOT NULL)),
  CHECK((state = 'recorded') = (recorded_at IS NOT NULL))
) STRICT;

CREATE TABLE study_review_notices (
  notice_id TEXT PRIMARY KEY,
  id TEXT NOT NULL, revision INTEGER NOT NULL,
  kind TEXT NOT NULL CHECK(kind = 'check_due'),
  owner_id TEXT NOT NULL, workspace_id TEXT NOT NULL,
  due_at REAL NOT NULL, window_json TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','deferred','available','acknowledged','suppressed')),
  reason TEXT CHECK(reason IN ('quiet','cap','stale','superseded_by_native','access_lost','opt_in_off','expired')),
  available_at REAL, available_day TEXT, acknowledged_at REAL,
  UNIQUE(id, revision, kind),
  CHECK((state IN ('available','acknowledged')) = (available_at IS NOT NULL AND available_day IS NOT NULL)),
  CHECK((state = 'acknowledged') = (acknowledged_at IS NOT NULL)),
  CHECK((state IN ('deferred','suppressed')) = (reason IS NOT NULL))
) STRICT;
-- at most one notice made available per account per local day
CREATE UNIQUE INDEX study_review_notice_daily ON study_review_notices(owner_id, available_day)
  WHERE available_day IS NOT NULL;

ALTER TABLE study_review_attempts ADD COLUMN owner_incarnation INTEGER;
ALTER TABLE study_review_attempts ADD COLUMN close_basis TEXT
  CHECK(close_basis IN ('finished','lease_expired','owner_restart','fenced','stopped'));
```

`retire_expired` keeps its current behavior for content and also deletes notices of retired reviews. It leaves `study_review_check_outcomes` rows in place until `retain_until` (proposed 180 days, OD-5), because they hold identifiers and grades only. The offer and signal identifiers are copied into the outcome row at check time, since retirement blanks the pin (`study_review_ledger.py:892-895`).

**S2: canonical ledger, new level** (`deeptutor/services/responsibility/ledger.py`). Only the new or changed elements are shown.

```sql
-- responsibilities: typed execution
ALTER responsibilities ADD work_kind TEXT NOT NULL DEFAULT 'tracking';
ALTER responsibilities ADD execution_policy TEXT NOT NULL DEFAULT 'tracking_only'
  CHECK(execution_policy IN ('tracking_only','bounded_model_v1'));
ALTER responsibilities ADD origin TEXT NOT NULL DEFAULT 'learner'
  CHECK(origin IN ('learner','offer','standing_request','teacher'));
ALTER responsibilities ADD origin_ref TEXT;     -- offer id and version, or occurrence id
-- blocker CHECK widened from 'execution_unavailable' to also allow 'owner_review','needs_decision','access_changed','source_withdrawn'

CREATE TABLE work_assignments (
  account_id, workspace_id, responsibility_id, assignment_id,
  scope_version INTEGER NOT NULL, kind TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('queued','active','awaiting_validation','satisfied','blocked','cancelled')),
  fence INTEGER NOT NULL CHECK(fence >= 0),       -- monotonic; bumped on every claim and fence
  attempt_count INTEGER NOT NULL CHECK(attempt_count BETWEEN 0 AND 3),
  output_contract_digest TEXT NOT NULL,
  PRIMARY KEY(account_id, workspace_id, responsibility_id, assignment_id),
  FOREIGN KEY(account_id, workspace_id, responsibility_id, scope_version) REFERENCES scope_versions
) STRICT;

CREATE TABLE work_attempts (
  attempt_id TEXT PRIMARY KEY,
  account_id, workspace_id, responsibility_id, assignment_id,
  fence INTEGER NOT NULL, owner_incarnation INTEGER NOT NULL,
  placement TEXT NOT NULL, adapter_id TEXT NOT NULL, adapter_version TEXT NOT NULL,
  lease_expires_at REAL,                              -- durable copy; LeaseTable is the timer
  status TEXT NOT NULL CHECK(status IN ('open','succeeded','failed','interrupted','cancelled','unknown')),
  failure_class TEXT, close_basis TEXT,
  stop_state TEXT NOT NULL DEFAULT 'none' CHECK(stop_state IN ('none','requested','confirmed','not_confirmed')),
  usage_state TEXT NOT NULL DEFAULT 'none' CHECK(usage_state IN ('none','reserved','settled','held')),
  FOREIGN KEY(account_id, workspace_id, responsibility_id, assignment_id) REFERENCES work_assignments
) STRICT;
CREATE UNIQUE INDEX work_one_open_attempt ON work_attempts(account_id, workspace_id, responsibility_id, assignment_id)
  WHERE status = 'open';

CREATE TABLE work_checkpoints (
  attempt_id TEXT NOT NULL REFERENCES work_attempts, seq INTEGER NOT NULL,
  stage TEXT NOT NULL, digest TEXT NOT NULL CHECK(length(digest) = 64),
  payload BLOB NOT NULL, accepted_at REAL NOT NULL,
  PRIMARY KEY(attempt_id, seq)
) STRICT;

CREATE TABLE native_operations (
  operation_id TEXT PRIMARY KEY,                      -- deterministic
  account_id, workspace_id, responsibility_id, attempt_id,
  target_owner TEXT NOT NULL CHECK(target_owner IN ('practice','mastery','notebook','classroom')),
  target_key TEXT NOT NULL, payload_digest TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('pending','recorded','refused')),
  UNIQUE(target_owner, target_key, payload_digest)
) STRICT;

CREATE TABLE usage_legs (
  leg_id TEXT PRIMARY KEY, payer_id TEXT NOT NULL,
  account_id, workspace_id, work_ref TEXT, attempt_ref TEXT,
  meter TEXT NOT NULL CHECK(meter IN ('model_tokens','fixture_units','effect_charge','attended_chat')),
  unit TEXT NOT NULL, reserved INTEGER NOT NULL, settled INTEGER,
  certainty TEXT NOT NULL CHECK(certainty IN ('reserved','settled','held')),
  CHECK(settled IS NULL OR settled <= reserved OR certainty = 'held')
) STRICT;
```

Fencing rule for every attempt write, enforced in the owner and verified by the affected row count: `UPDATE … WHERE attempt_id = ? AND status = 'open' AND fence = (SELECT fence FROM work_assignments …) AND owner_incarnation = ?`. Zero rows means a stale holder, and the write is refused.

---

## 14. First-release behaviour

"First release" means S1 in the T1a profile with adult pilot members. Where a situation cannot arise in S1, the row states the S1 behavior and the target behavior.

| Situation | Server behaviour | What the learner sees | Evidence or test |
| --- | --- | --- | --- |
| **An old client is still open** (a second tab or device shows a check that was submitted elsewhere) | The stale tab's `POST /guided` carries an old `version`. The ledger returns 409 unless the request exactly repeats the last accepted command, which returns the current projection (`study_review_ledger.py:595-600`). | "This check was submitted on another device at 08:14", with the recorded result. No second Practice event. | Extend `test_study_review_guidance.py` with a two-client case; vitest for the 409 copy |
| **The worker restarts** (API process restart during drafting, or between the check's ledger write and the Practice write) | New incarnation closes old attempts (`owner_restart`), usage `held`. A drafting revision is re-claimed; a revision with a draft resumes at `verifying`. Pending native operations are re-issued with the same `native_request_id`. Notices are recomputed. | Review: "Preparing… (restarted)". Check: "Saving to Practice…" then "Recorded". | Crash-point oracle (§12.4); SD-1 and SD-2 |
| **The learner moves workspace** (opens AVEN in another workspace) | Nothing moves. Every record is keyed by `(account, workspace)`. Continue in the other workspace does not list the check. | The check appears only in its own workspace. Inbox shows "1 due check in Workspace A", with a link that switches workspace. | `test_continue` workspace isolation case (new) |
| **The learner loses access** (pilot membership removed, account disabled, workspace archived) | `fence_ineligible` blocks queued and working reviews within one poll. Notices become `suppressed/access_lost`. Check routes return the generic 404. A pending native operation is refused `access_lost`; nothing is written to Practice. Outcome links already recorded stay as identifiers. | The item disappears from Continue and Inbox. An archived workspace stays readable where the platform allows reads, with no actions. | Revocation oracle (§12.4); existing `fence_ineligible` tests |
| **A teacher edits an assignment** | S1: there are no teacher assignments (R4 §7), so this cannot occur. Target (S3): the assignment has versions. Open work keeps the version it pinned and shows "Assignment changed on Tue (v4)". New work uses the new version. A withdrawn material withdraws dependent pins at read time. | S3: a banner on affected items, with "Open the new version". | S3 acceptance |
| **A notification becomes stale** (the check was done elsewhere, the source changed, the learner practised natively, or the review expired) | The notice moves to `suppressed` with `stale`, `superseded_by_native` or `expired`, and the Inbox count drops. If a stale notice link is opened, the server re-projects the current state. | "This check is no longer due" or "You practised this in Practice on Tue 09:12. You can still take the check." No action is shown on a withdrawn item. | Notice state tests; Continue projection tests |
| **The host vanishes during takeover** | S1: computer work and takeover are not available on the product server (Windows fixture only). Target (S6): the heartbeat lapses, the session moves to `contact_lost` with no input authority for anyone, the last frame is labelled "not live", the agent does not resume, and the session needs a cleanup witness before any new attempt (§9.4–§9.5). | S6: "Contact lost at 14:02. Nothing is running that you control. Stop or wait for the computer to reconnect." | S6 fixture case (§9.6) |

---

## 15. Migration and rollback

### 15.1 Principles

1. The attended tutoring path (Chat, Mastery, Practice, Reading) keeps working at every step. No slice changes turn admission, model selection, tool composition for adults, or the session stores.
2. Every migration is additive or behind a profile flag, and has a stated rollback.
3. No migration deletes user data. Records written by AVEN into native owners (S1 Practice events) are the learner's own answers. They stay valid after any rollback and keep their origin label.

### 15.2 By data class

| Data | S1 | S2 and later | Rollback |
| --- | --- | --- | --- |
| Existing turns and sessions | Untouched | Untouched. Turn IDs are recorded only as provenance. | n/a |
| Memory (L1–L3, journal, course notes, partner memory) | Untouched; repairs M-1, M-2 and M-4 are code changes behind a re-consolidation the user starts | S3: learning-policy accounts' `write_memory` and `learning_update` become proposals (OD-11). Existing content is labelled "written by AVEN" and stays editable. | Revert the code; content is unchanged |
| Legacy cron jobs | The cron tool is no longer mounted for Coworker sends or learning-policy accounts (OD-7). Existing jobs keep running. The rearm repair ships with a regression test. | S2: "Convert to a standing request" for adult chat jobs, as an explicit user action that creates the request and then cancels the job through the repaired cancel | Re-mount the tool by setting; jobs were never deleted |
| Partners | Untouched | Repairs to actor attribution and the owner key (§15.3) | Revert code |
| Study reviews | Schema v2 to v3 when `native_check` is first enabled. The upgrade writes a pre-upgrade copy next to the file. In-flight scheduled checks keep the `private` binding; only new schedules can bind to Practice. | S2 fold: an in-place upgrade copies reviews into the canonical ledger's new level under D14 backup fencing. The old file is kept read-only for one retention period (30 days), then retired. | S1: disable the flag (preferred) or restore the pre-upgrade copy, which loses outcome links but not Practice events. S2: the fold's restore cut. |
| Study Suggestions | Untouched | S2: the evaluator runs under the leader; `learner_claim` suppression added | Revert code |
| User data in native owners | Practice `outcome_json` may carry `origin` | Mastery linked evidence with source `study_review` (S2, OD-18) | Records stay; labels stay |

### 15.3 Legacy behaviours: repair, adapter or retire

| Legacy behaviour | Decision | Evidence required before switching |
| --- | --- | --- |
| Cron re-arms a job cancelled during its run (`cron/service.py:274-286, 395-399`) | **Repair**: write the post-run state only if the row still exists at the revision read before the run (conditional update, not upsert) | A cancel-during-run regression test (none exists today, R8 §5) and the R3 V4 synthetic probe both pass |
| Cron writes run state after the run, so a crash repeats the job | **Repair** for adult chat cron in S2 (occurrence row `UNIQUE(job_id, slot)` written before the run); **retire** for learner reminders in favour of standing requests | A kill-during-run test shows one run per slot |
| Cron tool mounted in Coworker sends and for learning-policy accounts | **Retire** in those contexts in S1 (OD-7) | Tool-composition tests for both contexts; the Coworker notice relabelled |
| Cron chat jobs bypass model grants, tool whitelist, learning policy and workspace (`cron/executor.py:123-196`) | **Repair** in S2: run through `TurnApplicationService` with the stored owner and workspace | Grant and whitelist tests on cron-originated turns |
| Partner-wide cron owner key; scheduled Partner replay without an actor (R5 §2c) | **Repair** in S2: key by partner and linked actor; refuse unresolved senders (R1 C3) | The `partner_key` synthetic probe shows the second user cannot list or cancel the first user's job |
| Partner lazy start uses a process-local lock | **Keep** under T1a, document it; repair with leader routing only if T2 is ever qualified | n/a |
| `ask_user` parks a process-local coroutine | **Keep** for attended chat; **adapter**: unattended work uses a durable waiting blocker | n/a |
| Memory-mode crash leaves `running` turn rows that only a new message clears (R3 §4.7) | **Repair**: a startup sweep in memory mode terminalises active rows with no lease as `worker_lost` | Synthetic restart test: the row is failed on startup and a subscriber stops polling |
| `TurnEventJournal` described as the live path but unused (R3 M1) | **Retire** the claim in the spec; keep the module until a cleanup slice | Spec drift report |
| Study-review ledger in DELETE journal mode (R6 M1) | **Repair** in S1: WAL with `synchronous=FULL` (OD-1) | The journal-mode probe reports `wal`; the 225-test study suite passes |
| Study-review lease never renewed (R5 G4) | **Repair** in S1 | Long-stage fixture: no second claim while the first is alive |
| In-process study-review executor outside D05 | **Adapter**: the owner-hosted executor tier (OD-2) | Owner receipt |
| Private check: ungraded, not unaided, no notice | **Repair** in S1 | S1 acceptance cases |
| Offers run in every worker | **Repair** in S2: leader-gated evaluation | Multi-process test: one evaluation per member per interval |
| Two unreconciled "I know this" claims | **Adapter** in S2: read-time reconciliation (§5.2) | Offer tests with an override present |
| Memory seen-set ignores later corrections (R8 M-1) | **Repair**: select by entity fingerprint | The R8 synthetic probe yields one LLM call and the correction |
| Deleted sources leave derived memory (R8 M-2) | **Repair**: mark dependents `source_withdrawn`, exclude them from L3 injection | Deletion test |
| Topic-source `available` never recomputed on deletion (R8 §4) | **Repair** in S2: compute at read time (OD-13) | Offer and pin tests after a KB deletion |
| Fixture code inside the product package (`u2_fixture`, `turn_fixture`) (R5 G6) | **Repair**: move to a testing package and add an import-linter contract | `lint-imports` and `check_architecture.py` pass |
| Two-hour evaluation window and `synthetic_uids` | **Adapter** in S2: a durable pilot profile with explicit start, end and retention, like the study-review profile (`study_review.py:106-117`) | Profile tests |
| Continue returns 404 with auth disabled | **Keep** (privacy by design) | n/a |

---
## 16. Owner decisions register

Each decision follows the S2/S3 receipt style: the question, the recommended option, the alternative, the consequence, and the evidence needed to decide. "Gate" names the phase gate (§12.8) that needs the decision. None of these is assumed by this document.

| ID | Owner | Question | Recommended | Alternative | Consequence of the recommendation | Evidence needed | Gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OD-1 | Platform | What is the study-review ledger's status beside the D03/D10 canonical database (R6 M1)? | Declare it a closed domain (the retained D03/D10 alternative) for S1, switch it to WAL with `synchronous=FULL`, and fold it into the canonical ledger in S2 | Fold now, at a new canonical level | S1 ships without in-place upgrade or D14. One more release runs two SQLite authorities. | Journal-mode probe; study suite green; S2 fold plan | G1 |
| OD-2 | Platform, security | Amend D05: is an owner-hosted, model-only executor tier allowed beside separately provisioned workers (R6 M3)? | Yes, for work kinds whose adapter has no tools and no egress other than the pinned model provider. Everything else uses separate workers. | Move study review to a separate worker | Model work shares the API process's failure domain, and a slow provider call cannot block the owner thread, because the executor is an asyncio task | Adapter conformance shows no tools and no storage access; lease renewal and restart closure tests | G1 |
| OD-3 | Product, learning | May a guided check for a Practice-sourced review record through the Practice owner with origin, aid and exposure? R6 §4a-16 keeps assisted and independent evidence apart; this writes an unaided, exposure-labelled attempt and nothing to Mastery. | Yes, in S1, Practice only | Keep the check private and add only a self-assessment | Practice scheduling responds to the check. The learner sees the event, labelled, in Practice history. | Duplicate-write oracle; label review; holdout comparison plan | G1 |
| OD-4 | Privacy, child safety (D-5, D-13, D-14) | Is there a learner route to durable work, and who grants it? | An entitlement per work kind, issued by a guardian or institution admin with a consent record. Unknown age is treated as a minor. Ages 16–17 are treated as minors for any audience beyond self. | Keep the blanket exclusion | Students can use guided review and native checks only after a consented grant | §17.4 negative matrix, revocation oracle, child-safety review of the model profile | G4 |
| OD-5 | Privacy (D12) | How long do outcome links live? | 180 days, holding identifiers and grades only, deleted on account erasure | Delete them with the review (at most 30 days) | Retention can be measured across a term | Record-class entry; erasure test | G1 |
| OD-6 | Product, privacy | May AVEN make a due check visible as an in-app notice? | Yes: explicit per-check opt-in, a window defaulting to 08:00–21:00 local, at most one a day, in-app only | No notices (status quo) | Learners who opt in are told on next open from any device | Shadow notice counts; acknowledgment rate threshold (§12.3) | G1 |
| OD-7 | Product, platform | Should the model-callable cron tool stay mounted for Coworker sends and learning-policy accounts (R6 M9)? | Unmount it in both contexts, repair the re-arm defect, and relabel the Coworker notice | Keep it and relabel only | Panel users cannot create chat schedules; main Chat for adults keeps them | Inventory of existing Coworker-created jobs before the switch | G1 |
| OD-8 | Platform | Inject a product occurrence clock so N6 can run outside the evaluation harness? | Yes in S2: wall clock for slots, monotonic timer for leases | Keep N6 fixture-only | Standing requests become possible | DST, restart and grace oracles | G3 |
| OD-9 | Product, privacy, security (D-8) | How do off-platform reminders coexist with S4-D2 (exact approval for every send, no standing mutation)? | A distinct `notice.deliver_self` operation to a verified self channel, under a D09 standing grant, through an outbox | In-app only | Reminders reach email or push without a per-send approval, limited to the learner's own verified channel | Channel verification; outbox `unknown` path; opt-out | G6 |
| OD-10 | Teacher, institution (D-11) | What is the teacher model: classes, rosters, assignments, permitted evidence fields? | Institution-scoped classes with versioned rosters and assignments. Teachers see a fixed field list per learner (stage, due counts, last check result), never raw answers by default. | Guardian-only supervision | Teacher journeys become possible | Teacher interviews; scenario F cross-user denial matrix | G4 |
| OD-11 | Privacy (D11) | What happens to model-written statements about learners (R8 M-6)? | For learning-policy accounts, `write_memory`, `learning_update` and course notes become proposals to the D11 owner. Adults get a correction route and a "written by AVEN" label. | Leave as is | Minors no longer accumulate unreviewable model statements | S1 verification of which tools learning accounts actually mount | G4 |
| OD-12 | Learning, product | Is branch abandonment a withdrawal of learning evidence (R8 §3.4)? | No. Evidence is turn-independent. Memory consolidation reads only the selected branch. | Treat abandonment as withdrawal | Answers given on an abandoned branch still count | Product review of examples | G3 |
| OD-13 | Platform | How does source deletion reach offers and pins (R8 §4)? | Compute availability at read time in S2; publish withdrawal events in S3 | Status quo | Offers and reviews stop citing deleted material | Deletion tests | G3 |
| OD-14 | Platform | Is the offer store a responsibility record (R6 M2)? | No. It is a derived suggestion store, per workspace, outside the canonical domain. Cross-workspace views come from the learner view. | Fold offers into the canonical ledger | Offers keep their own retention and scope | None beyond the classification | G1 |
| OD-15 | Security | How are remote workers enrolled, and what egress do they get? | Key-based enrollment, generation fencing, per-work-kind egress allow-lists through a proxy, model-blind credentials | No remote placement | Specialists and browser work become possible | §9 oracles; threat model review | G5 |
| OD-16 | Platform | Reopen D03 and D06 for multi-instance operation? | Not now. Measure pilot capacity first. | Reopen now | Single host through S3 | Capacity and availability data from pilots | — |
| OD-17 | Product, finance | How are the three meters unified? | Common usage legs and per-owner ceilings. Attended chat is reported but not charged to agent ceilings. No money until a price table has an owner. | One shared ceiling for everything | A learner's tutoring cannot exhaust their scheduled work | Usage read model | G3 |
| OD-18 | Learning | How does a Mastery objective check count? | Through `record_assessment` with a new source `study_review` and trusted linkage. It updates retention scheduling and is reported as "retention check", not mastery. | A `QuizAttempt` marked independent | Mastery level is unchanged by agent-mediated checks | Policy tests on `learning_stage` | G3 |
| OD-19 | Product | What parent state shows "Ready to review"? | `waiting` with blocker `owner_review` | `running` (UX spec) | The parent relation stays as approved | n/a | G3 |
| OD-20 | Product owner | Approve S1 as the first slice and its exact plan ([FIRST_SLICE.md](./FIRST_SLICE.md)) | Approve | Choose an alternative from §17.1 | Implementation can be planned | This document and the independent review | G1 |

---

## 17. Slice programme

### 17.1 Choosing the first slice

| Option | Journey | New authority | Reuses or duplicates | Proves an outcome? | Approvals and risk |
| --- | --- | --- | --- | --- | --- |
| **S1-A, Verified later check (chosen)** | Practice signal, offer, review, guided practice, delayed native re-attempt, outcome link, in-app due notice | A native operation into Practice with provenance; in-app notice | Extends guided review, offers, Continue and Practice. Duplicates nothing. | Yes: delayed retrieval recorded and graded by the Practice owner, linked to the intervention | OD-1, OD-2, OD-3, OD-5, OD-6, OD-7; adult pilot only |
| S1-B, Direct native due review | Offer, then `open` goes straight to Practice; measure later native outcomes | None | Already exists: the offer's `open` action returns the native href (`learning_offer_store.py:385-497`) | Partly: native outcomes without any agent contribution | None. It adds no agent value, so it becomes S1-A's **comparison arm**. |
| S1-C, Executable parent first | Make the responsibility parent execute study review, then build learner features | `execution_policy` beyond tracking; a new canonical level | Re-plumbs working code | No learner-visible change | In-place upgrade and D14 first; highest migration risk |
| S1-D, Student route first | Open guided review to consented students | Entitlements | Reuses guided review as is | No: the check is still private and ungraded | D-5, D-13, D-14 unresolved. Students also produce little native signal without `mastery_path` (R4 §5). |

**Decision: S1-A.** It is the smallest change that makes a learner-visible progression end in a native, graded, later outcome. It closes the three defects R4 found in guided review: not graded, not unaided, no native trace. It adds the missing due-time wake-up. It reuses the qualified mechanics rather than re-deriving them. S1-B is kept as the comparison arm: learners who choose "Open in Practice", and the holdout cohort, are measured the same way (§13.1). S1-C is deferred to S2, where a real need for standing work justifies it. S1-D waits for OD-4, and S1-A's Practice binding is chosen partly because it is the path a learning-policy student could reach later without making `mastery_path` grantable (§17.4).

### 17.2 What guided review already delivers, and what S1 corrects

| Already delivered (R4 §4, R5 §1.6) | Gap at `d5c45ac` | S1 correction |
| --- | --- | --- |
| Exact-revision guided practice; help and reveal recorded | none | Kept |
| Delayed check 12 h later, versioned, cross-device | Due is computed on read; no notice (R5 G2) | Due notice with window, cap and suppression reasons |
| Continue projection that hides cues | none | Adds notice state and "superseded" label |
| Source withdrawal rechecked on every read and write | none | Kept; also suppresses notices |
| Check answer stored as free text | Not graded; "private self-comparison evidence" is claimed by the spec but no judgment is stored (R4 mismatch 3) | Practice binding: graded by Practice. Private binding: a self-assessment is stored. |
| Check question is the last generated question | Visible on the result page and in the download; a one-question brief repeats a practised question (R4 §4) | Practice binding uses the native entry as the check, and all generated questions become practice. Private binding hides the held-back question in the result and download until the check is submitted. |
| Outcome stays in `study_review_guidance` and is deleted at expiry | No native trace; no link to the offer (R4 §3) | Outcome link to the Practice event, retained under OD-5 |
| Five-question reviews leave Q4 unused (`study_review_guidance.py:38-40`) | Wasted item | Practice binding uses up to three generated questions for practice. Private binding is unchanged. |
| Lease of 180 s, never renewed | Duplicate spend possible (R5 G4) | Renewal plus restart closure |

### 17.3 S1 "Verified later check": decisive summary for FIRST_SLICE.md

**Journey (adult pilot member, Practice-sourced).**

1. Monday 19:05. Study Suggestions shows "Review: derivative of ln x (Practice, due since Sunday)" with its why line. This is existing behavior.
2. The learner accepts. The brief is prepared and admitted through `/api/study-reviews/offers/{offer_id}`. Existing.
3. The owner-hosted executor drafts and verifies the review with lease renewal. The review appears as Ready in Inbox and Continue.
4. The learner starts guided review. They practise up to three generated questions, and help and reveal are recorded. After the last comparison the schedule step says: "Your check is the original Practice question, with no hints, from Tuesday 07:05. [ ] Remind me in AVEN (08:00–21:00, Europe/London)." The learner ticks the box. The guidance becomes `scheduled` with `binding = practice`, and a notice row is created as `deferred` (07:05 is before the window).
5. Tuesday 08:00. The notice becomes `available`. Inbox shows "Due checks (1)". Continue lists the check first on any device, with no title, source or reference cue.
6. On a phone, the learner opens the check. They see only the Practice question and its options, with no hint, reveal, source link or reference. They optionally tap a confidence level, then submit.
7. The server records the pending native operation, then calls `PracticeStore.review` with the deterministic `native_request_id` and `origin = {kind: "guided_check", review_id, revision, aid: "none", exposure: "reviewed_reference", delay_s}`. Practice re-checks the answer: incorrect forces `again`, and correct records `good`. For a prose item, `check` stores the answer and moves to `submitted`; the comparison then shows the reference, the learner self-rates with `rate`, and only then is the native operation created and recorded with `self_report = true`.
8. The comparison shows the reference and "Recorded in Practice: Good. Next due Friday." Practice history shows the event labelled "Check after guided review · no hints available · 12 h after review".
9. If the learner had already practised the entry natively before Tuesday, the notice is suppressed `superseded_by_native`, and the check stays available with that label.

**Owned components.**

| Component | Change |
| --- | --- |
| `deeptutor/services/responsibility/study_review_ledger.py` | Schema v3 (§13.4); WAL and FULL; `renew`; `close_restart_attempts`; check outcome and notice methods: `schedule_check`, `submit_check`, `record_outcome`, `pending_outcomes`, `release_due_notices`, `acknowledge_notice`, `suppress_notices`; `retire_expired` covers notices |
| `deeptutor/services/responsibility/study_review_guidance.py` | `binding`; `submitted` phase; `rate` and `self_assess` actions; question split for Practice binding |
| `deeptutor/services/responsibility/study_review_checks.py` (new, pure) | `native_request_id()`, `notice_release(due_at, window, now, day_taken) -> (state, available_at)`, rating rules |
| `deeptutor/app/study_review.py` | Heartbeat renewal in `_work`; incarnation at start; loop steps for notice release and pending-outcome reconciliation; availability reason for unsupported topologies |
| `deeptutor/app/study_review_checks.py` (new) | `PracticeCheckPort`: resolve the binding from the pin at scheduling, read the entry for the check view, call `PracticeStore.review` with origin, map conflicts |
| `deeptutor/services/practice/storage.py` | `review(..., origin: dict | None = None)` stored in `outcome_json`; history projection exposes the origin label |
| `deeptutor/api/routers/study_reviews.py` | Extended guided payloads; `GET /notices`, `POST /notices/{id}/acknowledge`; private binding hides the held-back question in detail and download |
| `deeptutor/api/routers/continue_targets.py` | Notice state and superseded label |
| `deeptutor/agents/_shared/tool_composition.py` and the turn request surface hint | `cron` not mounted for learning-policy accounts or Coworker sends (OD-7) |
| `deeptutor/multi_user/entitlements.py` (new) and `app/container.py` | Entitlement reader behind `learner_entitlements_enabled = false`; negative tests only |
| `web/features/study-review/GuidedReviewPage.tsx`, `StudyReviewResultPage.tsx`; `web/features/responsibilities/Inbox.tsx`; `web/features/companion/CompanionConversation.tsx`; the Practice history view | Check view, remind control, Due checks section, Coworker label, origin label |
| Contracts in the same change | `spec/backend/api-responsibilities.md` (private study review section), `spec/backend/api-practice.md`, `spec/backend/api-learning-offers.md` (unchanged API, note on notices), `spec/web/features-responsibilities.md` |

**Record and API changes.** Schema v3 as in §13.4. `GET /api/study-reviews/{id}/guided` adds `binding`, `check {kind, question, options}`, `outcome {state, rating, correct, recorded_at, next_due_at}`, `notice {state, reason}`, `remind` and `window`. `POST` accepts `{command_id, revision, version, action, answer?, confidence?, rating?, self_assessment?, remind?, window?}` with actions `help | reveal | answer | advance | check | rate | self_assess | remind`. The pilot profile gains `native_check: bool` (default `false`).

**User controls.** The remind toggle and window when scheduling. "Not now" on an available notice. "Stop reminders for this check". Optional confidence. Self-rating for prose items. All existing offer controls stay.

**Observability.** The metrics of §8.6 and §12.6, plus the measures of §12.1 through an operator-only aggregate route with cells under 5 suppressed.

**Fixtures.** The fixture model (`tests/responsibility/evaluation_app.py`), the controlled guided clock, synthetic adult members, Practice entries (an objective multiple-choice item and a prose item), a learning-policy account, and crash-point hooks after tx1 and after the Practice write.

**Entry criteria.** Gate G1 (§12.8).

**Exit criteria.** Gate G2: every acceptance case below passes at L2 on Linux; one live provider run on a qualified Linux host reaches `ready` for a real pilot member; rollback (flag off, then restore of the pre-upgrade copy) rehearsed; contracts updated; `check_architecture.py` and `lint-imports` pass.

**Key acceptance cases.**

| ID | Case | Expected |
| --- | --- | --- |
| AC-1 | Happy path (journey steps 1–8) | One Practice event with origin; outcome link `recorded`; notice `acknowledged` |
| AC-2 | Exact repeat of the check command | Same projection; still one Practice event |
| AC-3 | Kill after tx1; kill after the Practice write; kill after tx2 | Exactly one Practice event and one `recorded` link in each case |
| AC-4 | Practice question edited after the pin | Review withdrawn; check unavailable; notice `suppressed/stale`; no Practice write |
| AC-5 | Native Practice review of the entry before due | Notice `superseded_by_native`; check still available; `preceded_by_native = 1` |
| AC-6 | `due_at` before the window | `deferred`, then `available` at the window start, within one poll |
| AC-7 | Two checks due the same day | One notice `available`; the other in Continue only, `suppressed/cap` |
| AC-8 | Member removed during `scheduled`, during `submitted` and during drafting | No writes after removal; notices `access_lost`; generic 404 |
| AC-9 | Learning-policy account on every route, foreground and background, with entitlements off | Denied, as today |
| AC-10 | Private binding (chat-sourced review) | Held-back question absent from the result and the download before the check; self-assessment stored |
| AC-11 | Stage longer than 180 s | Lease renewed; no second claim |
| AC-12 | Restart mid-stage | Prior attempt closed `owner_restart`; usage `held`; resume from checkpoint |
| AC-13 | Schedule on desktop, check on a 412 px phone | No cue before submission; keyboard and screen-reader announcements as §11.4 |
| AC-14 | Stale tab | 409 with the recorded result |
| AC-15 | Review retention expiry | Guidance and notices scrubbed; outcome link keeps identifiers until `retain_until`; Practice event unaffected |
| AC-16 | Holdout member | No offers, so no reviews or notices from offers; native Practice outcomes still measured |
| AC-17 | `native_check = false` | New schedules use the private binding; pending native operations still reconcile |
| AC-18 | Coworker send asking to "remind me daily" | No cron job is created; the reply says scheduling is not available from the panel |

**Rollback.** Set `native_check` to false. If code must roll back below v3, restore the pre-upgrade copy. Practice events written by S1 stay, labelled.

**Out of scope for S1.** Students, Mastery-bound checks, standing requests, external delivery, the parent fold, payer ceilings, and teacher surfaces.

### 17.4 The student eligibility barrier and how to prove its authorized expansion

**The barrier.** `NativeResponsibilityAccess.current` and `current_account` deny any account whose preset is `learner` or whose grant has a `learning_policy` (`app/container.py:124-125, 206-207`) [code, R7 V1]. It applies before any pilot file is read, in the foreground and in the background evaluator. An operator cannot enroll a child, even by editing the pilot JSON, and every account aged 6–15 has a learning policy by construction (R4 §5).

**Why S1 is shaped around it.** A second barrier sits behind the first: `mastery_path` is not grantable to learning accounts (`multi_user/grants.py:23-26`), so students produce little native Mastery evidence. Practice, by contrast, is reachable through the `chat` surface mapping for `/api/question-notebook` (`api/routers/auth.py:680-726`), and Practice entries arise from Book focus-checks when the `books` surface is granted (R4 §1.1, §5). Binding S1's check to Practice means a student expansion needs only the adapter barrier opened, not a new tutoring capability.

**Proving the expansion before broader release.** Each step is a gate with evidence, in order.

1. **Seam, off.** S1 ships `entitlements.py` and the adapter branch behind `learner_entitlements_enabled = false`. Evidence: AC-9 passes with the flag both off and on but with no entitlement present.
2. **Negative matrix (L2).** With the flag on in the evaluation harness, these must hold: no entitlement means denied (foreground and background); an entitlement for one work kind does not grant another; an entitlement in workspace A does not grant B; expired and revoked entitlements are denied; a guardian without `manage_restrictions` cannot issue one; a learner cannot self-issue; a device credential cannot use one; an admin cannot issue one without a consent record. This extends `tests/responsibility/test_handoff_access.py::test_token_free_recheck_applies_every_slice1_predicate_except_token`.
3. **Revocation oracle.** Revoking an entitlement stops every write within one poll and every read at once. Notices become `access_lost`. Queued work is fenced through `fence_ineligible`.
4. **Guardian visibility.** The guardian report lists what is enabled, when it was granted and when it last ran, with no learner content.
5. **Child-safety review.** The model profile for minors (age band, locked persona, output limits) is reviewed. OD-11 memory gating is verified. Cron is unmounted (S1).
6. **Shadow, then consented pilot.** First synthetic learner accounts in the evaluation harness. Then one consented pilot under owner-approved D-5, D-13 and D-14, with its own measurement window.

### 17.5 Later slices

```mermaid
flowchart LR
  S1["S1 Verified later check"] --> S2["S2 Durable learning work on the parent"]
  S2 --> S3["S3 Students and teachers"]
  S2 --> S4["S4 Host placement and specialist delegation"]
  S4 --> S5["S5 Real authorized connector actions"]
  S3 --> S5
  S4 --> S6["S6 Browser and computer work, takeover, cross-device"]
```

| Slice | Dependency | User outcome | New authority | Operational burden | Proof required |
| --- | --- | --- | --- | --- | --- |
| **S2 Durable learning work on the parent** | S1 at G3; D14 minimum; OD-8, OD-12, OD-13, OD-17, OD-18, OD-19 | An adult sets "on weekdays at 18:00, if items are due, prepare my review" and returns on any device to a ready review. Mastery objective checks are recorded as retention evidence. Study artifacts save to the notebook. | D09 standing grant on a real clock (in-app notices only); `execution_policy = bounded_model_v1`; native operations into Mastery linked evidence and the notebook | Product clock, in-place upgrade with backup and restore drill, payer ceilings with real tokens, leader-gated offer evaluation | Occurrence oracles (DST, restart, grace); fold upgrade and restore drill; no duplicate occurrence work; revocation stops future occurrences; SSE re-entry |
| **S3 Students and teachers** | S2; OD-4, OD-10, OD-11 | A consented student uses guided review with native checks. A teacher prepares differentiated worksheets from assigned materials, shares one with a group after exact approval, and sees only permitted evidence. A guardian sees what is enabled. | Entitlements; teacher class role; the first real authorized action, `classroom.share_artifact`, internal to the platform, with the principal rule | Consent records, rosters, support, child-safety review | §17.4 proof; scenario F cross-user denial matrix; share and withdraw; audit trail |
| **S4 Host placement and specialist delegation** | S2's executor port; OD-15 | An independent learner asks for a source-linked brief from authorized sources. A specialist runs on a managed remote worker and returns cited artifacts, which the learner reopens on another device. | Enrolled P3 workers; a specialist principal with an authority envelope; egress allow-list; read and generate only | A second host, key management, egress proxy, monitoring | Enrollment and revocation oracles; adapter conformance across local, remote and simulated runs; one L3 remote run; unreachable-worker semantics (S2-D3) |
| **S5 Real authorized connector actions** | S4 for monitors, S2 for reminders, S3 for class sharing to an LMS; OD-9 | Monitor an authorized course feed and get a review offer when it changes. Opt-in email reminders to a verified own address. Add a study session to the learner's calendar after exact approval. | Provider credentials held by the dispatcher; operations with lookup; `notice.deliver_self` | Provider registration, token refresh, rate limits, reconciliation-inbox operations | Per-adapter lookup qualification; outbox `unknown` path exercised; provider-side revocation; scenario D and E cuts |
| **S6 Browser and computer work, takeover, cross-device** | S4; Linux isolation qualification; OD-15 | A learner delegates "find the primary source for my project" to an isolated browser, watches from a phone, takes over on a laptop to sign in to the library, hands back, and reopens the result from the phone. | P4 and P5 sessions; control intervals; P6 paired device (watch and local helper) | Session hosts, image updates, cleanup verification, abuse monitoring | §9.6 fixtures; control-interval oracle; contact-lost and cleanup-witness oracles; scenario C |

Cross-device continuity grows across the sequence: S1 makes a due check reachable from any device through Continue and the notice; S2 adds the SSE feed for work items; S6 adds paired devices and takeover handoff between devices.

### 17.6 The attended tutoring path throughout

No slice changes Chat turn admission, model selection, tool composition for adult accounts (apart from unmounting `cron` for Coworker sends in S1), the session stores or the Mastery and Practice tutoring flows. Every slice's acceptance suite includes the existing turn recovery and replay tests (`tests/app/test_waiting_turn_recovery.py`, `test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py`; 13 passed in R8) as a regression gate.

---

## 18. Risks, open questions and assumptions

| # | Item | Kind | Handling |
| --- | --- | --- | --- |
| 1 | S1 measures delayed retrieval of a reviewed item, not transfer to new problems | Limitation | Stated in every report. Transfer waits for S2 Mastery objective items. |
| 2 | Pilot sizes are too small for causal claims | Limitation | Descriptive reporting with counts and intervals; holdout comparison only in aggregate |
| 3 | No live provider run has reached `ready` on Linux (claims audit 6.2) | Risk | Exit criterion of S1 (G2) |
| 4 | The study-review executor shares the API process's failure domain | Risk | OD-2; lease renewal; restart closure |
| 5 | Two closed SQLite domains persist until S2 | Risk | OD-1; cold backups taken together |
| 6 | Whether learning-policy accounts actually mount `write_memory`, `learning_update` and `cron` (R8 M-6 versus `apply_learning_policy` blanking requested tools) | Open question | Verified in S1; feeds OD-7 and OD-11 |
| 7 | PocketBase, Docker and multi-worker topologies are code-inferred only (R7 §4.5) | Limitation | Unsupported for durable work until a qualification run |
| 8 | Teacher semantics do not exist in code (R4 §7) | Open question | OD-10 before S3 |
| 9 | Every widening needs an owner round (R6 §7) | Process cost | Gates listed per slice (§12.8) |
| 10 | The studies' recovery claims have no L3 evidence (R1 §8, R2 §9) | Limitation | Patterns are adopted only as mechanisms and are qualified in AVEN |

Assumptions: the qualified single-host profile remains the deployment target through S3; the pilot JSON files remain the enrollment mechanism for adults until S2's durable pilot profile; owners keep the slice-by-slice process (R6 §4a-14).

---

## 19. Evidence matrix cross-reference

[EVIDENCE_MATRIX.md](./EVIDENCE_MATRIX.md) merges R1's rows E1–E24 and R2's rows F1–F24. This table shows where each consequential pattern lands in this design.

| Rows | Pattern | Decision here | Section |
| --- | --- | --- | --- |
| E1, E4, F12 | Occurrence key written before work, in one transaction with it | Adopt for every scheduler; legacy cron repaired or retired | §6.2, §15.3 |
| E2, E3 | Record a missed slot; grace window | Adapt: notices only, never learning due-ness (R1 C2) | §6.3 |
| E5 | Database-clock leases with `skip locked` | Defer until OD-16 | §4.5 |
| E6, F4 | One active run per key | Adopt as a partial unique index | §13.4 |
| E7, F5 | Consume-once exact approval bound to a digest | Adopt (already richer in AVEN); add `target_version` and `required_principal_role` | §10.2 |
| E8, R1 C4 | "Allow always" standing approval | Reject for minors and class audiences; owner decision for adults | §10.2, OD-9 |
| E9 | Read the receipt before deciding | Adopt | §10.3, §11.5 |
| E10, F6, F7 | Interrupted or unknown outcome, no blind retry | Adopt | §7.5, §7.7 |
| E11 | Repeat measured from successful completion | Reject for learning reminders | §6.3 |
| E12 | Revocation polled during a run | Adapt: recheck at checkpoints and tool boundaries | §7.4 |
| E15, R1 C5 | Chat-open brief with model triage | Defer; any future "today in your studies" card lists native due items only | §6.4 |
| E16, F14 | Saved suggestions with evidence pointers; accept creates deterministic work | Adopt (existing offers) | §6.1 |
| E18 | One server-computed status with documented precedence | Adopt | §11.1 |
| E19 | Outbox with `unknown` on restart | Adopt for external reminders | §10.3 |
| E20 | Unattended runs get a smaller, explicit tool profile | Adapt as `UnattendedToolProfile` | §8.5 |
| E21, F11 | Team delegation by mailbox and watermark | Reject the correlation; explicit parent-to-assignment requests in S4 | §17.5 |
| E22, F9, R2 C4 | Takeover as a client toggle | Reject; server-side control interval | §9.4 |
| E23 | Masked sign-in as a typed wait | Adopt the principle | §9.2 |
| E24 | Client-only attention state | Reject | §6.4 |
| F1 | Client request key persisted with the draft | Adopt | §11.5 |
| F2, F8 | Guard before every write; stop requested is not stop confirmed | Adopt | §7.4, §7.6 |
| F3 | Recovery re-plans from a checkpoint and never resumes the model loop | Adopt as `replan_from_checkpoint` | §8.4 |
| F10 | Process-local human-input waiter | Reject for unattended work; durable waiting blocker | §7.2 |
| F13 | Watch fenced on source revision | Adapt for course-change monitors | §6.2, S5 |
| F15 | Deterministic notice keys | Adopt | §7.9 |
| F16, R2 C6 | Memory forget that does not propagate | Adapt provenance; add derived-view invalidation | §5.5 |
| F17 | Typed harness capability descriptor | Adopt | §8.2 |
| F18 | Ordered cursor re-entry | Adopt | §11.3 |
| F19, R2 C3 | Signed links verified without a session lookup | Adapt: recheck the grant when served; no input authority | §9.3 |
| F20 | Isolated browser worker with its own egress proxy | Adapt for P3–P4; defer persistent profiles | §9.1 |
| F22 | Harness tool authority delegated wholesale | Reject | §8.4 |
| F23, R1 C3 | Single-operator identity | Reject | §5.1 |
| F24 | Chat stop versus task cancel | Adopt with distinct labels | §11.1 |
