# R7: Completeness critic for research R1–R6

**Scope.** This report checks R1–R6 against every research requirement in the handoff (`research/research/aven/personal-agent-architecture-claude-handoff.md`). It covers §"Start from this Git handoff" (the reading list and reconciliation), §"Read the comparative studies as an engineer" and §"Reconstruct the current platform before changing it". It also spot-verifies high-stakes claims against source. The review was read-only. HEAD is `8078ad3`, which adds only research docs on top of `d5c45ac`. The handoff file was introduced by `d5c45ac`, and the code matches `b63d235e`.

Legend: **C** = covered, **P** = partially covered, **M** = missing.

## 1. Gap list

### 1a. Handoff setup and reconciliation

| # | Requirement | Status | Where |
|---|---|---|---|
| H1 | Record the handoff commit and the analysed code revision | C | R3 header, R5 header (`d5c45ac` introduced the handoff, confirmed with `git log --diff-filter=A`) |
| H2 | Compare `b63d235` with audit base `e796dd1` | C | R5 header (44 commits, 138 files), R3 header (8 backend files), R4 §0 |
| H3 | Read implementation-status, implemented capabilities, implementation plan, capability inventory | C | R5 §3 (IS, CAP, INV, PRA, CA), R4 mismatches |
| H4 | Read `architecture-opportunities.md` | **M** | No R-file cites it (grep: 0 hits) |
| H5 | Read spec README and package contracts | C | R3 mismatches M1, M7, M9 |
| H6 | Read programme ledger and acceptance plan | C | R6 §2, §3 |
| H7 | Reconcile audit vs branch vs pilot vs closed evaluation | C | R5 §3 (30 rows), R6 §6, R3 mismatches, R4 mismatches |
| H8 | Keep frontend affordance, controlled receiver and live capability apart | C | Every file (L1/L2/L3 tags). R5 §4 has a per-capability table. |

### 1b. Comparative studies

| # | Requirement | Status | Where |
|---|---|---|---|
| S1 | Read all 11 specs end to end | C | R1 (6 specs), R2 (5 specs) |
| S2 | Read the Superbot architecture with both layer specs | C | R2 §1.2, §7 |
| S3 | Inspect the 5 screenshots: states and limits | C | R2 §3.1–3.5 |
| S4 | Follow pinned upstream sources | P | R1 §0 U1–U9, R2 §0 U1–U8. Not fetched because of budget: OpenDots voice, Slack and connections; OpenDuet brief and task projection; AionCore Team; OF `db.ts` startup `outcome_unknown` marking; SB `screen.rs`. These stay [study-source]. The gap is recorded, so this is acceptable. |
| S5 | Keep screenshot and harness evidence apart from source and production evidence | C | R1 §0 legend and §8, R2 §3 |
| S6 | AionUi questions: identity/state vs harness; chat, schedule, recovery, team, files, remote, return | C | R1 §1. Team delegation is study-source only. |
| S7 | OpenDots questions: policy, recurring runs, research, takeover, reviewed pages, connectors; text/voice/Slack; owner of status, work and delivery | P | R1 §2. Voice and Slack (E13, E14) are not upstream-verified. |
| S8 | OpenDuet questions: brief, discovery, triggers, handoff, approvals, delivery, living thread; evidence for persistence, scope, recovery, revocation | C | R1 §3, §3.2 |
| S9 | OpenFuse questions, including browser re-entry vs backend authority | C | R2 §7 OpenFuse |
| S10 | Superbot questions, including what an active or unavailable screen proves | C | R2 §7 Superbot, §3.2 |
| S11 | Evidence matrix with all required columns | C | R1 §5 E1–E24, R2 §4 F1–F24 |
| S12 | Candidates that combine several products | P | There are two separate matrices and no merged one. Overlapping pairs need consolidating: E7/F5 (exact approval), E10/F6 (uncertain outcome), E22/F9 (takeover), E1–E4/F12 (routine), E18/F18 (status and re-entry), E16/F14 (suggestions). |
| S13 | At least one counterexample | C | R1 §6 C1–C6, R2 §5 C1–C6 |

### 1c. Runtime reconstruction

| # | Requirement | Status | Where |
|---|---|---|---|
| R-1 | Startup | C | R3 §1.1–1.3 |
| R-2 | Authentication | C | R3 §2.1 |
| R-3 | Account and workspace resolution | C | R3 §2.2–2.3, §2.5 |
| R-4 | Interactive admission | C | R3 §3.2–3.3 |
| R-5 | Model selection | C | R3 §3.3 |
| R-6 | Tool composition | C | R3 §3.4 |
| R-7 | Turn leases | C | R3 §4.1–4.2, V2 |
| R-8 | Event journals | C | R3 §4.3, M1 (`TurnEventJournal` is unused in production) |
| R-9 | Branching | P | R3 §4.5 is thin. The branch-scoped source inventory is [doc] only. Edit/regenerate interaction with leases is not traced. |
| R-10 | Tail replay | C | R3 §4.6 |
| R-11 | Orphan recovery | C | R3 §4.7, V2 |
| R-12 | Process shutdown | C | R3 §1.4 |
| R-13 | One request per normal entry point | C | R3 traces 1–5 (WS, HTTP domain, background admission, CLI, SDK). Partner HTTP `/api/partners/{id}/chat` is mentioned but not traced. |
| R-14 | Contracts for cron, Partners, domain sync and responsibility workers | C | R3 §5, R5 §1.3, §2b, §2c |
| R-15 | SQLite stores | C | R3 §6 |
| R-16 | PocketBase stores | P | R3 §6 and T3 cover them from code only. Recovery of PB-only users is an open inference (R3 gap 10). PB was never run. |
| R-17 | In-process paths and Redis | C | R3 §4.1, §6, state inventory |
| R-18 | Runtime dependencies per deployed configuration | P | R3 §7, R5 §2f. The Docker/compose bind-mount on ext4 is "plausible", not run. Multi-worker and Redis were not exercised. |
| R-19 | Source and durability of every state | C | R3 state inventory, R4 record inventory |

### 1d. Learning evidence path

| # | Requirement | Status | Where |
|---|---|---|---|
| L1 | Mastery objectives, independent vs assisted, spaced repetition | C | R4 §1.1 |
| L2 | Practice review receipts | C | R4 §1.2 |
| L3 | Reading sources and positions | C | R4 §1.3 |
| L4 | Courses, books, tasks | C | R4 §1.4. Task-board injection into turns is [doc]. |
| L5 | Journal | C | R4 §1.4, §2a |
| L6 | Memory | **P** | R4 §1.4 is [doc: spec] only. R2 §9 explicitly deferred it. Nobody traced the `write_memory` path, L2/L3 consolidation, forget or correction propagation, or derived-view rebuild in code. Design domain 1 ("corrections or withdrawal propagate") depends on this. |
| L7 | Files and knowledge retrieval | P | R4 §1.4 has one row. RAG and KB behaviour for non-learner accounts and file-library artifacts are not traced. |
| L8 | Inbound: how each record enters a turn, suggestion, plan, review or artifact | C | R4 §2 |
| L9 | Reverse trace: owner, evidence revision, scope, outcome, control | C | R4 §3 |
| L10 | Gaps: aggregation, identity, stale evidence, withdrawal, teacher assignments, preferences | C | R4 §6, §7 |
| L11 | Keep fact, inference, activity, settled assessment and summary distinguishable | C | R4 inventory (F/I/A/S/M) |
| L12 | Learner-preset and learning-policy gate | C | R4 §5, R3 §2.2, R5 G5, R6 4a-15 |
| L13 | Guided-review outcome write path | C | R4 §4 (synthetic probe), R5 §1.6 |
| L14 | Topologies that can run the pilots | C | R5 §2f, R3 §7 |
| L15 | Age and consent policy in eligibility | C | R4 §5 (`adult_confirmed` is an operator assertion, and no guardian-consent record exists) |

### 1e. Coworker work path

| # | Requirement | Status | Where |
|---|---|---|---|
| W1 | Coworker in Chat, Continue, tracking, receipts, handoff, accounting, exact effects, review and offer stores | C | R5 §1.1–1.9 |
| W2 | Guided-review changes since the audit | C | R5 §1.6, R4 §0, §4 |
| W3 | Reusable seams | C | R5 §5, R3 seams, R4 hooks |
| W4 | Turn replay vs suspended execution | C | R5 §2a (tests run), R3 §4.8 |
| W5 | Cron rearm after cancellation | C | Reproduced three times: R1 M2, R3 V4, R5 §2b |
| W6 | Shared Partner behaviour | C | R5 §2c (synthetic run) |
| W7 | Guarded browser projections | C | R5 §2d |
| W8 | Pilot vs fixture separation | C | R5 §2e |
| W9 | Reproduce claims in isolated settings | C | R5: 847 pytest and 622 vitest passed, plus synthetic runs. R3 V1–V4. R4 probe. |
| W10 | Live (L3) evidence | P (inherent) | No L3 anywhere. The Linux live study-review run is inconclusive (R5 §3 row 17). |

## 2. Cross-file inconsistencies

1. **The test environment is described inconsistently.** R1, R2, R3, R4 and R6 say `fastapi`, `httpx` and `pytest-asyncio` are missing, so many claims are tagged [test-exists]. R5 later ran 847 pytest and 622 vitest tests, and `import fastapi` now succeeds. The following tags are now stale because R5 ran the tests:
   - R3 V0 (`test_waiting_turn_recovery`, cron tests)
   - R4 (`test_study_review_guidance`, `test_continue`, `test_learning_offers`)
   - R6 (`tests/responsibility/*`)
2. **R3 §0 item 7 overstates the gate for Study Suggestions.** It says "Both pilot services … require … exactly one backend worker". `LearningOfferService.start` checks only `access.enabled()` (`app/learning_offers.py:177-179`), so Study Suggestions runs in every worker. R3 §5, R3 T2 and R5 §2f say this correctly.
3. **R1 Q1 is answered by R4.** R1 asked whether the unaided check reaches Mastery. R4 §4 shows that nothing reaches Mastery or Practice.

## 3. Spot verification (opened at HEAD)

| # | Claim | Cited by | Result |
|---|---|---|---|
| V1 | The native access adapter denies `preset=="learner"` or any `learning_policy`, in both the foreground and background checks | R3, R4, R5, R6 at `app/container.py:124-125, 206-207`; `enabled()` requires native auth and no PocketBase (`:46-48`) | **Verified** |
| V2 | The guided outcome is one UPSERT into `study_review_guidance`. It has version and last-command replay, no receipt row, and no import of a learning or practice writer. `retire_expired` deletes guidance with `secure_delete`. | R4 §4, R5 §1.6 at `study_review_ledger.py:572-631, 876-889`; the guidance module imports only stdlib and errors | **Verified** |
| V3 | The check is scheduled at 12 h, only if before `min(review expiry, pilot end)`, else `finished`. With 5 questions, Q4 is unused. "Due" is computed on read. | R4, R5 at `study_review_guidance.py:12, 38-40, 122-144` | **Verified** |
| V4 | Cron rearms: `cancel_job` deletes the row, then `_run_job` upserts after `on_job`. `CancelledError` is not caught, so the job re-fires. The partner owner key is partner-wide. | R3, R5 at `cron/service.py:274-286, 367-399, 64-69` | **Verified** |
| V5 | Leases and fencing: the responsibility `LeaseTable` is in memory and does not survive restart. The memory coordinator fencing counter starts at 0 per process, and `list_expired_turn_ids` knows only this process's turns. The study-review lease is 180 s and is never renewed. | R2 M8, R3 V2, R5 G4 at `leases.py:1-7`, `coordination/memory.py:19, 90-96`, `app/study_review.py:31, 363` (no `renew`) | **Verified** |
| V6 | `QuizAttempt.independent` defaults to `True`. `learning_stage` treats `independent and is_correct` as independently demonstrated. `mastery_path` is not in `LEARNING_CAPABILITIES`. | R1 C1, R4 §5 at `learning/models.py:139`, `policy.py:110-121`, `grants.py:23` | **Verified** |
| V7 | The product owner raises `occurrence_clock_unavailable` because the container never passes a clock | R5, R6 at `owner.py:405-406`; grep finds no `occurrence_clock` in `container.py` | **Verified** |

No cited high-stakes claim was found to be wrong. The only inaccuracy is the summary overstatement in §2.2.

## 4. What the architect still needs before design

1. Read and reconcile `architecture-opportunities.md` (H4).
2. Trace the memory write, correction and withdrawal path in code (L6). This is needed for domain 1 propagation and for D11 "one memory write owner" (R6 M5).
3. Merge R1 and R2 into one deduplicated candidate matrix (S12).
4. Re-tag the stale [test-exists] items to the R5 runs (§2.1).
5. Treat the PocketBase, Docker and multi-worker topology claims as code-inferred only (R-16, R-18).
