# Codex resume handoff: AVEN S1 hardening and later slices

| Field | Value |
| --- | --- |
| Updated | 2026-11-28 |
| Repository and branch | `Suraj-creation/UCI`, branch `claude/affectionate-maxwell-27vh8y` (develop and push only here; no pull request unless the owner asks) |
| Handoff checkpoint | `545566f9659ce1f1033f8844297a6dc329eeaa22` (X6 fixture repair, with a full Windows web pass. Verify with `git ls-remote origin claude/affectionate-maxwell-27vh8y`) |
| Binding brief being executed | [S1_HARDENING_PROMPT_2026-11-27.md](./S1_HARDENING_PROMPT_2026-11-27.md) (owner-approved, commit `4d816cc`) |
| Done in this lane | Hardening and independent product review through H5. The H6 Windows fixture audit is published for `2293b0d1e`. The nine inherited test failures were repaired and `check:fast` passed on Windows and in the portable Linux run on `545566f96`. The standalone Plan session produced the cross-device scope for later slices. |
| Still to do | Obtain an approved Linux runner with a supported writable local mount. UCI Cloud runs Linux, and its available storage failed the project preflight. Run exact-candidate T17/T23 including Linux X6 and E8, and satisfy the operator gates before the live canary (§7). The pilot stays off through qualification. [Runner evidence](./implementation/S1_VERIFICATION_RECORD.md#linux-runner-access-and-qualification) |

This file is the single entry point for whoever resumes the work (Codex or another agent). It gives the context, the references, the exact resume procedure, the remaining batch briefs and the later-slice direction for backend and frontend. Everything it says is grounded in files on this branch; when this file and a binding file disagree, the binding file wins (order of authority in §3.1).

---

## 0. Paste-ready prompt for Codex

~~~text
$engineering-workflow Resume AVEN S1 release hardening on Suraj-creation/UCI, branch claude/affectionate-maxwell-27vh8y.
1. Fetch the branch and confirm the remote contains the handoff checkpoint named in
   spec/egm/personal-learning-agent/CODEX_RESUME_HANDOFF_2026-11-27.md. Work only on this branch, fast-forward pushes only, no PR.
2. Read that handoff file in full, then the binding brief S1_HARDENING_PROMPT_2026-11-27.md, AGENT.md, WORKFLOW.md,
   FIRST_SLICE.md §13 tasks T19-T23 and §10.3 AC-68..AC-81, and the H0, H1, H2 sections of
   implementation/S1_IMPLEMENTATION_NOTES.md.
3. Continue from the first unfinished batch in the status table, through H6 (T23: full T17 on one
   exact candidate plus an independent audit), using the batch briefs in §5 of the handoff file. For every batch:
   implement test-first -> independent fresh-context review written to implementation/reviews/<id>-review.md ->
   fix -> verify, at most two rounds. Reviewers must be fresh chats/subagents that did not write the code.
4. Preserve reviewed work. Never read or commit .env, data/ or keys. Commit trailers and rules as in §4.4 of the handoff.
5. Return: the verified remote SHA of the qualified candidate and of the verification-record commit, test commands and
   results, defects found, and every gate still open before the live canary, keeping implementation status,
   exact-candidate fixture evidence, the live canary and the measured pilot separate.
~~~

---

## 1. Context in one page

**Product.** AVEN is an agent-native learning platform: Python backend `deeptutor/` (FastAPI), Next.js web app `web/` (responsive, no native mobile app), Typer CLI `deeptutor_cli/`. The flow is CLI / WebSocket `/ws` / SDK -> `TurnApplicationService` -> `TurnEngine` -> `ChatOrchestrator` -> tool or capability registry.

**Assignment.** `research/research/aven/personal-agent-architecture-claude-handoff.md` asked for the architecture of an always-available personal learning agent and the first student-facing slice. The design package is this folder; the recommendation is **Design A** (extend the native responsibility and learning paths; ARCHITECTURE.md §4).

**S1 "Verified later check".** After a guided study review, an adult schedules a later check (minimum 12 h). When due, an optional in-app reminder (Due checks in Inbox, Continue) brings the learner back; the check is answered without hints, and for Practice-bound objective items the answer is written as an **original native Practice event** with provenance (`origin`, `aid`, `reference_access`, delay). Prose items are self-rated and labelled self-reported. It is adult-only, workspace-scoped, behind flags that default off (`native_check: false`, `due_notices: "shadow"`, entitlements off). It claims delayed recall after review, never independent mastery or transfer.

**Why hardening.** The whole-slice review (`implementation/reviews/FINAL-slice-review.md`) and the earlier T17 on `a80342c` left integrity gaps the owner wanted closed before a live canary. These covered authority at every native write, keyed settlement, Practice-only owners on restore, complete verification, the D-6 open measure, the two end-to-end Practice controls, and how the check is presented. The current T17 record is for `2293b0d1e`.

**Four milestones, always reported separately.**
1. Implementation pushed (code and contracts on a commit).
2. Exact-candidate fixture verification (full T17 on that one SHA: tests, packaged browser audits, rehearsals on temporary homes).
3. Live one-adult canary (X3 / AC-43) on the approved Linux host with a live provider. **Not run.**
4. Measured D-6 pilot (7 days consented shadow, 14 days visible accrual, up to 21 days read-only follow-up; ≥30 distinct eligible learner–item checks across ≥5 attested adults). **Not started.**

---

## 2. Current state

### 2.1 Commit history of this lane (oldest first)

| Milestone | Commits | Result |
| --- | --- | --- |
| Design package, review, owner decisions | up to `69311f4` (first S1 code commit; pre-S1 base `1e6881c`) | Approved 2026-11-26 |
| Continuation brief reconcile | `4dabb0a`, `295a25d` | Approved |
| Backend B3R, B4, B5, B6 | `d7df5bd`, `5d19827`, `30a6d7c`, `e02d7ba` (verified `0685296`) | Approved |
| BC backend carry-overs | `641ae14` | Approved |
| B7 web guided page | `cd743d9` | Approved |
| B8 due checks, Continue, captions, i18n | `f086005` (verified `07cf57c`) | Approved |
| B9 crash harness, audits, contracts | `7f8d5d0` (verified `a80342c`) | Approved |
| T17 record on `a80342c` | `f9292b7` | 65/68 AC pass, AC-16/57 partial, AC-43 live |
| Whole-slice review and fixes | `5fda35f`, `a92819f`, verified `08572e7` | F1–F4 fixed; F5–F10 minor |
| Owner hardening brief | `4d816cc` | Binding |
| **H0** spec reconcile | see `git log --oneline 4d816cc..HEAD` | Approved after review/verify |
| **H1** authority at every native write, single settlement path, AC-48(b) blocked claim | `b9bd8b2`, review `708f811`, fix `b03bc74`, verified `d764af7` | Approved |
| **H2** paired-backup restore ownership, OD-5 disposition, complete verification | `a0d5ff5` and its review/fix/verify commits | __Approved after fresh independent verification on the fixed-cut scope__ |
| **H3** true due opens, D-6 windows, shadow boundary, native Practice controls | `0f9acd9`, review `09203c8`, fixes `5292805` and `0b12f62` | Independently verified on Windows. Linux and packaged browser in H6 |
| **H4** elapsed captions, safe guided Markdown, locale copy and phone audits | `b30d7ed`, review `312370c`, fix `799befb` | Product independently verified. Original packaged native journey passed; exact fixed-revision browser runs pending |
| **H5** whole-hardening review, safer backup custody and one writer through shutdown | `5547534`, `2538d25`, `2e8a5b7`, `2293b0d` | Product fixes independently verified. Exact fixture qualification belongs to H6 |
| **H6** exact Windows fixtures and independent audit | product `2293b0d`; audit record `7004b1d` | Both S1 package audits and independent native replay passed. Linux, X6, E8 and deployment gates are tracked in the record |
| **X6 repair** | `545566f96` | The nine inherited failures pass. Full Windows web gate passed with 1,626 Node tests and 2,066 Vitest tests. Exact Linux rerun remains part of T17. |
| **S2–S6 Plan** | `PLAN-AVEN-CROSS-DEVICE-R01` | The [cross-device plan](./CROSS_DEVICE_PLAN_2026-11-28.md) records currently evidenced surfaces, platform acceptance, the S2.1 boundary, and later decisions. |

Run `git log --oneline 4d816cc..origin/claude/affectionate-maxwell-27vh8y` for the exact list. Each batch section in `implementation/S1_IMPLEMENTATION_NOTES.md` lists files, ACs with test names, deviations and open issues; each review is in `implementation/reviews/<id>-review.md` with a "## Verification" section.

### 2.2 What the hardening already changed (H0–H5)

- **Spec (H0).** OWNER_DECISIONS gained "Hardening clarifications (2026-11-27)". FIRST_SLICE.md: OD-5 disposition settled (delete the erased account's Practice backup when it cannot be purged safely; retire a shared or unprovable cut; keep unrelated clean cuts); §8.2/AC-48(b) "zero new provider dispatches or reservations; a local claim closes blocked with its honest reason"; AC-45 amended to the real elapsed delay; shadow is observation (§8.4/§8.6, suppress before release); §8.7/§6.2/§9.1 alignment; new acceptance cases **AC-68 to AC-81**; tasks **T19–T23** in §13 mapped to H1–H4 and H6. ARCHITECTURE.md §17.8 "Durable invariants carried from S1 hardening" (planning only).
- **H1 (T19).** `PracticeCheckPort` makes a final current account, workspace, pilot and source authority decision before **every** new Practice transaction, version-conflict retries included, ordered against observed revocation with a persisted access witness and a narrow gate. Replays never replace the admission evidence of the committed event. The test-only expiry callback is gone; ledger expiry only scrubs content and settlement stays with the keyed port (AC-15 on the product path). AC-48(b): withdrawal detected -> zero provider dispatches and zero reservations; the local claim closes blocked, reported separately from provider attempts and usage, and is not re-claimed. Process-kill harness extended with revocation causes (see the H1 notes for the exact causes covered on Linux).
- **H2 (T20).** `fence-restore` checks verified identity against the owners of paired Practice inventory files, including owners with zero study-review rows; an erased Practice-only owner blocks restore with files unchanged, and the operator can finish after deleting the file or retiring the cut; digest comparison with the approved inventory; all paired files must be cold; interrupted copy/inventory generations are re-established. `verify` / revocation checks cover all retained links by pagination and refuse a clean verdict on an empty or unreadable cut. See the H2 notes and review for details and any residual items.
- **H3 (T21).** An authorized due navigation writes an open receipt independently of reminder acknowledgement. Bounded D-6 windows use actual releases, counted opens and missing-receipt evidence. Shadow opportunities cannot release retroactively. Ordinary holdout Practice remains available. Two reviewed revisions preserve their native events and the operator report deduplicates the eligible learner–item observation while reporting the later check separately. See [H3 verification](./implementation/reviews/H3-review.md#verification).
- **H4 (T22).** Practice captions use the persisted delay in localized units and distinguish objective and self-rated checks. Guided stems, choices and comparisons render stored Markdown and math with a focusable question heading and no loaded images or external links. The phone audit covers the longer earlier question and comparison and the review-only Ready fallback. See [H4 verification](./implementation/reviews/H4-review.md#verification).
- **H5.** Fenced restore requires each current owner's paired file, recognizes shared physical files in the inventory, and uses inventory positions in the operator output. Graceful close caps the resolver wait while the last admitted thread retains the store lock through settlement. Native submission checks the same owner period again after awaited Practice reads. See [H5 verification](./implementation/reviews/H5-hardening-review.md#verification).

### 2.3 Open items carried into the remaining batches

- From the T17 record and final review: D1 (X6 web failures, inherited, see §6.3), D2 AC-57 partial and D3 AC-16 partial (H3), D5 Ready-filter path at 320 px (H4), D9 German 200 % companion overflow (tracked separately, not S1), F7 notice-open under-count (H3), F8 caption (H4).
- B3 m3 reverse-order notice supersession (H3: newest eligible revision owns the reminder, AC-78).
- Documented limits that stay: B5 m2 prospective-to-private exposure (private fallback self-assessments sit outside native retention and held-back efficacy claims); usage-table index deferred to the next relevant schema change; F6 guided-page polling kept.
- Every open issue listed at the end of the H0, H1 and H2 notes sections. Read them before H3.

---

## 3. Reference map

### 3.1 Order of authority

1. The owner's latest brief: [S1_HARDENING_PROMPT_2026-11-27.md](./S1_HARDENING_PROMPT_2026-11-27.md).
2. [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md) (OD-1…OD-23 S1 gate decisions, continuation clarifications, hardening clarifications).
3. [FIRST_SLICE.md](./FIRST_SLICE.md) (the implementable S1 plan).
4. [ARCHITECTURE.md](./ARCHITECTURE.md) (target architecture and slice programme).
5. Package contracts under `spec/backend`, `spec/web`, `spec/cli-infra`, `spec/tests` (must be updated in the same change as the code).
6. Code at HEAD wins on **facts**; the briefs and spec win on **behaviour**.

### 3.2 This design package (`spec/egm/personal-learning-agent/`)

| File | Use it for |
| --- | --- |
| [README.md](./README.md) | Package index and reading order |
| [ARCHITECTURE.md](./ARCHITECTURE.md) | §0 current capabilities and first change; §2 current/target maps; §4 Designs A/B/C and the recommendation; §5 identity, context, learner evidence, entitlement seam; §6 proactivity (offers vs standing requests, triggers, schedules, budgets, invalidation); §7 durable orchestration (admission, lifecycles, leases/fencing, idempotency, stop, restart, sequence diagrams, transaction boundaries); §8 harness engineering (adapter contract, tool authority, parity tests, module placement); §9 remote worker, browser and computer placement (placement classes, enrollment, takeover, cleanup); §10 reviews, effects, costs and messages; §11 continuity, UI and accessibility (nine questions every work surface answers, transport, narrow screens, stale actions); §12 learning evaluation and operations (measures, gates, rollback); §13 lifecycles, data ownership matrix, work/attempt/receipt schema sketch (S1 v3 and S2 canonical ledger); §15 migration and rollback; §16 owner decisions register; §17 slice programme (S1 summary, student barrier, later slices S2–S6, §17.7 owner direction, §17.8 durable invariants); §18 risks |
| [FIRST_SLICE.md](./FIRST_SLICE.md) | §2 journey and variants; §3 G1/G2 gates and X1–X9; §4 owned components and layering; §5 schema v3 DDL, forward/backward migration, Practice record shape, pilot profile, entitlement store, retention; §6 API (guided review, notices, Continue, Practice, availability, operator routes, idempotency keys, authorization order §6.9, web client types); §7 controls; §8 recovery and failure behaviour; §9 observability (log events, metrics, operator summary, shadow measurement, audit, alerts); §10 fixtures, test commands and the **§10.3 acceptance table (AC-1…AC-81, AC-3P)**; §11 flags, rollback steps, pilot enablement and D-6; §12 student barrier; §13 tasks T1–T23; §14 architect answers |
| [OWNER_DECISIONS_2026-11-26.md](./OWNER_DECISIONS_2026-11-26.md) | Binding decisions and clarifications |
| [S1_CONTINUATION_PROMPT_2026-11-26.md](./S1_CONTINUATION_PROMPT_2026-11-26.md) | Earlier owner brief (OD-5, OD-17 account-wide 61,440 tokens / rolling 24 h, OD-2 bounded retry, AC-64, D-6, canary) |
| [S1_HARDENING_PROMPT_2026-11-27.md](./S1_HARDENING_PROMPT_2026-11-27.md) | The brief this handoff executes |
| [EVIDENCE_MATRIX.md](./EVIDENCE_MATRIX.md) | Patterns from AionUi, OpenDots, OpenDuet, OpenFuse, Superbot with decisions per pattern |
| [BRANCH_RECONCILIATION.md](./BRANCH_RECONCILIATION.md) | Claims where older audits, status docs and code disagree, with verdicts |
| [REVIEW_DISPOSITIONS.md](./REVIEW_DISPOSITIONS.md) | The 48 design-review findings and their dispositions |
| `research/R1`–`R8` | Study analyses, runtime reconstruction (R3), learning evidence path (R4), Coworker work path (R5), prior programme decisions (R6), completeness critic (R7), gap fill (R8) |
| `reviews/` | Design-phase goldfish reviews |
| `implementation/S1_IMPLEMENTATION_NOTES.md` | Per-batch record (B1–B9, BC, FINAL, H0–H2…): files, ACs and tests, deviations, open issues, review rounds |
| `implementation/S1_VERIFICATION_RECORD.md` | Exact-candidate T17 fixture evidence, independent audit and remaining qualification gates for `2293b0d1e` |
| `implementation/reviews/` | B1–B9, B3R, BC, SPEC-RECONCILE, FINAL-slice, H0, H1, H2 reviews with verification sections |

### 3.3 Repository-level guidance

| File | Use it for |
| --- | --- |
| `AGENT.md`, `CLAUDE.md` | Agent guide, commands, rules (`.env`/`data/` never read or committed; layering) |
| `AGENTS.md` | Upstream design notes |
| `WORKFLOW.md` | Engineering workflow (`$engineering-workflow` in Codex): routes, Plan/Implement/Review chats, gates |
| `SKILL.md` | CLI usage |
| `spec/README.md` | Architecture and contract index (start here for any package) |
| `spec/VERIFICATION_REPORT.md`, `spec/DRIFT_REPORT.md` | Spec-vs-code reports |
| `spec/egm/persistent-personal-agent/` | The earlier Coworker programme (acceptance plan, execution and security, owner alignment, workload decision); map its commitments before S2+ (ARCHITECTURE §17.7 "Prior Coworker commitments") |
| `research/research/aven/*.md` | Handoff, backend current state (2026-11-25), capability inventory, gap analysis, Coworker product/UX spec and implementation plan, production-readiness assessment, recommended roadmap |
| `.importlinter`, `scripts/check_architecture.py`, `web/.dependency-cruiser.cjs` | Layering rules that must stay green |

### 3.4 Package contracts touched by S1 (update with code)

- Backend: `spec/backend/api-responsibilities.md` (S1 verified later check), `api-practice.md`, `api-learning-offers.md`, `multi-user.md` (entitlement seam, off), `services/responsibility.md`, `services/practice.md`, `services/cron.md`, `services/session-turns.md`, `agents-_shared.md` (OwnerToolPolicy / origin_surface), `core-logging.md` (structured event allow-list).
- Web: `spec/web/features-responsibilities.md` (S1 section), `contracts.md`, `i18n-locales.md`, `tests.md`.
- CLI: `spec/cli-infra/cli.md` (study-review commands).

### 3.5 S1 code map

Backend:

| File | Role |
| --- | --- |
| `deeptutor/services/responsibility/study_review_ledger.py` | Schema v3 ledger (SQLite, WAL, store lock): reviews, guidance, checks, links (`native_request_id`), notices, shadow rows, usage reservations (OD-17), receipts, erasure, expiry scrub, verification queries |
| `deeptutor/services/responsibility/study_review_checks.py`, `study_review_guidance.py`, `study_review_errors.py` | Check and guidance value logic, error types |
| `deeptutor/app/study_review.py` | Application service: background loop (`poll_once`: suppress then release; reconciler; retry/exhaustion), work body with source checks and AC-48(b), operator summary, `verify_outcome_links` / revocation checks |
| `deeptutor/app/study_review_checks.py` | `PracticeCheckPort`: per-`native_request_id` coordination, final admission before each Practice transaction, read-before-refusal, keyed refusal |
| `deeptutor/app/container.py` | Wiring, `bookkeeping_account` |
| `deeptutor/api/routers/study_reviews.py` | Guided review, notices, receipts (`GET /commands/{id}`), availability, operator routes |
| `deeptutor/api/routers/continue_targets.py` | Continue targets for due checks |
| `deeptutor/services/practice/storage.py` | Native Practice store (owner of Practice records); provenance fields |
| `deeptutor/multi_user/entitlements.py`, `identity.py` | Student entitlement seam (off), identity checks for erasure and restore |
| `deeptutor/services/cron/*`, `deeptutor/agents/_shared/tool_composition.py` | Coworker `origin_surface` and cron unmount (AC-18) |
| `deeptutor/logging/events.py`, `formatters.py` | Per-event field allow-list for managed sinks |
| `deeptutor_cli/study_review_cmd.py` | `study-review` CLI: `purge-copy`, `fence-restore`, inventory, `verify`, operator commands |

Frontend:

| File | Role |
| --- | --- |
| `web/features/study-review/GuidedReviewPage.tsx`, `GuidedCheck.tsx`, `GuidedSchedule.tsx`, `guidedFormat.ts`, `pending.ts` | Guided review page, cue-free check, schedule step (remind control only when `can_remind`), pending/receipt recovery (sessionStorage scoped by principal and workspace) |
| `web/features/study-review/DueChecks.tsx`, `StudyReviewInbox.tsx`, `web/features/responsibilities/Inbox.tsx` | Due checks section in both Inbox paths (30 s poll, Open acknowledges) |
| `web/features/study-review/StudyReviewResultPage.tsx` | Truthful result/status copy |
| `web/features/study-review/api.ts`, `model.ts` | Client types, command ids, receipt lookup |
| `web/features/continue/ContinueCard.tsx` | Continue labels (Check due, Saving to Practice…, practised on {date}) |
| `web/components/learning/practice/PracticeSession.tsx`, `PracticeAnswerField.tsx`, `web/lib/practice-api.ts` | Practice captions and provenance display |
| `web/contracts/schema/openapi.json`, `web/contracts/generated/api.ts` | Generated contracts (`npm run contracts:generate`) |
| `web/locales/*/app.json` | i18n (German informal register) |
| Tests: `web/tests/guided-review.spec.tsx`, `study-review-due-checks.spec.tsx`, `study-review-guided-api.spec.ts`, `study-review.spec.tsx`, `practice-workflow.spec.tsx`, `responsibility-inbox.spec.tsx`; e2e `web/tests/e2e/native-check.audit.ts`, `offer-review.audit.ts`, `study-review.audit.ts` | |

Backend tests: `tests/responsibility/test_study_review_{native_check,ledger,execution,checks,guidance,notices,native_crash,live}.py`, `tests/responsibility/evaluation_app.py` (process-kill harness app), `tests/cli/test_study_review_cmd.py`, `tests/api/test_continue.py`, `tests/api/test_practice.py`, `tests/multi_user/test_entitlements.py`, `tests/services/cron/test_cron_service.py`, `tests/logging/*`, `tests/app/test_turn_owner_policy_metadata.py`.

---

## 4. How to resume

### 4.1 Start-up checks

```bash
cd UCI && git fetch origin claude/affectionate-maxwell-27vh8y && git checkout claude/affectionate-maxwell-27vh8y && git merge --ff-only FETCH_HEAD
```

```bash
git status --short && git log --oneline -12
```

Confirm the remote contains the checkpoint in the header table and the working tree is clean. If H2 shows an unfinished review round in the notes (`### H2 review round N` without a matching "## Verification" in `implementation/reviews/H2-review.md`), finish that round first (§4.3).

### 4.2 Read before editing

1. This handoff; the hardening brief; `AGENT.md`; `WORKFLOW.md`.
2. FIRST_SLICE.md §13 T19–T23 and §10.3 AC-68…AC-81, plus every section the next task cites.
3. `implementation/S1_IMPLEMENTATION_NOTES.md` sections H0, H1, H2 (deviations and open issues are obligations).
4. The relevant contract under `spec/backend` / `spec/web`, then the code and its tests.

### 4.3 Per-batch protocol (the one used for every batch so far)

1. **Implement** (one chat): recovery check (`git status`, partial commit of this batch?), record `base_commit`; test-first; most conservative interpretation when ambiguous (privacy-protective, no new authority, no evidence inflation, truthful copy) and record it as a deviation; run touched tests plus the related S1 suites, layering checks and, for web, `npm run check:fast`; append `## <id> — <title>` to the notes; commit `feat(s1): <id> <title>`; push.
2. **Review** (a fresh chat that did not write the code): read brief, spec, notes, the full diff and surrounding code; run tests; severities blocker / major / minor; write `implementation/reviews/<id>-review.md`; commit `docs(s1): <id> review`; push.
3. **Fix** (implementer chat or a new one): verify each finding (reviewers can be wrong), fix blockers and majors test-first, cheap minors, rebut wrong ones with evidence; append `### <id> review round N` to the notes; commit `fix(s1): <id> review round N`; push.
4. **Verify** (the reviewer, fresh context): resolved/unresolved per blocker/major, new findings; append `## Verification` to the review; commit `docs(s1): <id> verification`; push. At most two rounds; if majors remain after two rounds, stop and bring the decision to the owner.

### 4.4 Commands and rules

- Backend tests, fresh home every time, focused files:
  ```bash
  export DEEPTUTOR_HOME=$(mktemp -d) && timeout 600 python -m pytest <files> -q -p no:cacheprovider
  ```
  The whole `tests/responsibility` directory exceeds 10 minutes; run the `test_study_review_*.py` files plus the CLI, Continue and logging files as one group (about 3 minutes, 554 passed / 1 skipped at `08572e7`).
- Layering: `python scripts/check_architecture.py` (must print `Architecture boundaries: OK`) and `lint-imports`.
- Web (in `web/`): `npx vitest run <files>`, `npm run typecheck`, `npm run lint`, `npm run contracts:check` (`contracts:generate` after backend schema changes; also `python scripts/export_frontend_contracts.py --check` from the root), `npm run i18n:check`, full gate `npm run check:fast`.
- Packaged browser audits: `PW_CHROMIUM_PATH=<chromium> python scripts/verify_responsibility_slice.py --phase native-check-browser` (also `offer-review-browser`, `study-review-browser`, `companion-browser`). Do not reinstall Playwright browsers if one is provided; traces off.
- Known pre-existing failures (not S1): web `chat-idle-recovery` (test:node, 1), `explainer-workspace-delivery` (6), `handoff-effect-replay` (2); `companion.audit.ts:1026` German 200 % zoom; backend 22 tests in `tests/agents`, `tests/services/session`, `tests/services/config` fail in a fresh home (missing `agents.yaml`).
- Never read, print or commit `.env`, `data/`, keys. No network or live-provider tests. Rehearsals on temporary homes only.
- No history rewriting (no reset --hard, rebase, amend of pushed commits, force push). Stage explicit paths. Fast-forward pushes to `claude/affectionate-maxwell-27vh8y` only; on rejection, `git fetch origin <branch> && git merge --no-edit FETCH_HEAD`, then push.
- Respect `.importlinter` and `web/.dependency-cruiser.cjs`. Keep diffs small; update the matching contract in the same change.
- Commit trailers used on this branch (keep the owner's convention for the resuming agent's own identity):
  ```text
  Co-Authored-By: <agent> <noreply@...>
  ```

---

## 5. Remaining batch briefs

Each brief is the obligation list; FIRST_SLICE §13 and §10.3 hold the authoritative task text and oracles.

### H3 — FIRST_SLICE T21: shadow to visible, the D-6 open measure, reminder supersession, AC-16 and AC-57 (ACs 16, 57, 75, 76, 77, 78)

Backend (`deeptutor/app/study_review.py` `poll_once` / `_release_for_profile`, operator summary; `study_review_ledger.py` `release_due_notices`, supersession, aggregation; `api/routers/study_reviews.py`; contracts):
- **Shadow is observation (AC-77).** An opportunity that passed in shadow stays unreleased after the switch to visible; the check stays reachable in Continue; live release needs a current eligible notice and per-check consent inside the visible window; released history and explicit dispositions are preserved; stop and shadow stay distinct. Test before, during and after the boundary, including restart (a fresh service over the same home) and a late wake-up.
- **D-6 open measure (AC-76).** A minimal, idempotent, scoped "open" action (or equivalent receipt) recorded on the first actual authorized opening of the exact eligible due check after release, from Inbox (Due checks row), Continue or an authorized direct route, with the entry point as provenance. Fetch, poll, prefetch, display, submission alone and "Not now" are not opens; dismissals and suppressions stay intact; later engagement stays separate. Report: denominator = distinct notices first made available in the visible accrual window, keyed by notice id and available time (not creation time); "due check opened after availability" across all entry points, with Due-checks-row opens reported separately; missing receipts flagged as incomplete evidence; no summing of privacy-suppressed small daily cells; the "fewer than 20 % of at least 20 available notices" rule runs on the corrected measure and returns reminders to shadow; reminders stay in shadow if the observation cannot be made reliably. Remove the acknowledged-count from that rule.
- **Newest eligible revision owns the reminder (AC-78, fixes B3 m3).** Regardless of scheduling order; an old tab cannot rearm a superseded reminder; replays spend no notice slot and create no event; older authorized checks remain answerable.
- **AC-16 end to end.** A holdout member gets no offer-derived work (offer/prepare denied) and can still complete ordinary native Practice: assert the native result, the expected schedule update and an origin-free event.
- **AC-57 end to end and AC-75.** Two legitimate revisions of the same item checked in a deterministic sequence -> two genuine native Practice events; the later carries the expected preceding-practice provenance; the qualified cohort query counts one eligible learner–item observation (changed items and private self-assessments excluded from objective evidence; prior practice, intervening reviews, schedule changes and missing follow-up distinguished). Label the newest-200 summary and the first-later-event lookup as descriptive aids, not G3 evidence.
- Schema additions additive, with migration and rollback (§5.2, §5.3) kept valid.

Frontend: the guided page sends the open action once per actual open with its entry point (Due checks row, Continue, direct; derive from the link or a query parameter); DueChecks/Continue links carry the entry point; vitest for each entry point, "Not now", cross-device replay; contracts regenerated.

Tests: `tests/responsibility/test_study_review_notices.py`, `_native_check.py`, `_ledger.py`, `tests/api/test_continue.py`, web vitest for DueChecks and the guided open action; `npm run check:fast`.

### H4 — FIRST_SLICE T22: caption, Markdown question, copy, 320 px audits, contracts (ACs 45, 79, 80, 81)

- **Caption (AC-45 amended).** Actual elapsed time from scheduling from the persisted `origin.delay_s`, localized units (hours; days and hours for long gaps), neutral fallback for legacy records; "Check after guided review" and "no hints in the check" only for objective checks; prose self-ratings labelled self-reported; never "unaided"; reference access still treated as retrievable. Every locale.
- **Question rendering (AC-81).** The stored guided question renders through the existing safe Practice Markdown and math renderer inside a semantic heading, with keyboard focus preserved and the cue-free check contract intact (no answer, hint or reference in the check step).
- **Copy (AC-79).** German `studyReview.notice.*` in the informal register; "scheduled chat job" used consistently in the Coworker location copy (`companion.scheduleLocation` and siblings), every locale.
- **320 px (AC-80).** Extend `web/tests/e2e/native-check.audit.ts` and the packaged phase to 320 px for the question and the earlier comparison/answer paths with a long prompt and math: `scrollWidth <= clientWidth`, every control ≥ 44 px. Audit the `StudyReviewInboxPage` Ready-filter Due checks path with a fixture, or record exactly where it is excluded from the qualified path. Keep D9 separate.
- **Contracts.** `spec/web/features-responsibilities.md` and `spec/backend/api-responsibilities.md` match the actual open/acknowledge behaviour (§8.7), caption rule and Markdown question; `core-logging.md` / §9.1 match `deeptutor/logging/events.py` and the copy disposition outcomes and refusal codes.
- Tests: vitest captions (several delays including legacy null, de and en), Markdown/math and heading focus; i18n, contracts, `check:fast`; run `native-check-browser` and `offer-review-browser` and report counts.

### H5 — whole-hardening review (fresh reviewer)

Scope `git diff 4d816cc HEAD` in the context of the whole slice since `1e6881c`. Check every item of the hardening brief is implemented or recorded as an owner/operator gate; cross-batch integration (authority at every native write across foreground, version retry, reconciler and restart; no caller settles outside the keyed port; blocked claims vs attempts vs usage in the operator summary; restore ownership and complete verification; shadow->visible; the open measure end to end; AC-16/AC-57; caption, Markdown, copy; contracts match code; flags still default off; earlier clients compatible; layering). Run the **combined** logging suite (`tests/logging` together with all `tests/responsibility/test_study_review_*.py` in one session) to exercise F9. Write `implementation/reviews/H5-hardening-review.md`, then the fix/verify loop.

### H6 — FIRST_SLICE T23: full T17 on one exact candidate, then an independent audit

1. Clean tree; HEAD is the candidate; record its full SHA.
2. Backend in isolated fresh homes: every §10.3 file; process-kill, recovered-receipt, Practice, Continue, cron, auth, backup/CLI and logging suites; the X7 turn-recovery regression set (`tests/app/test_waiting_turn_recovery.py`, `test_blocked_session_reclaims_itself.py`, `tests/runtime/coordination/test_journal_recovery.py`); one combined logging + study-review run; E8 as a named full `pytest tests` run in a fresh home with failures classified.
3. Layering, contracts export check, web contracts/i18n/lint/typecheck and `check:fast` with each step also run separately.
4. **Baseline comparison (brief item 1).** Temporary worktree of `1e6881c` with the same `web/node_modules`; run the X6 failing tests on base and candidate; table: test -> base -> candidate -> inherited / regression / fixture setup error. Run `companion-browser` and record D9 separately. X6 stays red until cleared; no blanket waiver; any exception needs an explicit owner decision naming paths, risk, scope, expiry and owner. Genuine baseline fixes go in separately reviewable commits.
5. Browser: both X2 audits, the legacy `study-review-browser` flow, the H4 320 px audits.
6. Rehearsals on seeded temporary homes with the real CLI (`python -m deeptutor_cli.main study-review ...`): §11.2 steps 1–4 with code rollback (fence-restore, v2 claim query); a restored v3 cold cut with paired Practice backups where verify reports checked links > 0, zero unreadable and empty findings in both recorded-missing and refused-present checks across both databases; purge-copy of the last member; wrong/empty identity source refused with byte-identical copy; erased Practice-only owner blocks restore unchanged, then completes after delete/retire; digest mismatch and warm paired file blocked. Counts and codes only.
7. Rewrite `implementation/S1_VERIFICATION_RECORD.md` for this candidate with the four evidence kinds separate, the full AC table (AC-1…AC-81, AC-3P), process-kill causes covered on Linux, baseline table, browser results, rehearsal transcripts, defects (closed ones marked with their commit), the remaining gates (§7) and §9.5 owner decisions updated to the hardening resolutions.
8. Commit only the record (`docs(s1): T17 verification record for <short sha>`), push, verify with `git ls-remote`.
9. **Independent audit** (fresh reviewer): candidate equals the last product-code commit and no product file changed after it (`git diff --stat <candidate> HEAD -- deeptutor deeptutor_cli web tests scripts` empty); spot-check ≥12 AC rows (including AC-15, 16, 45, 48, 57, 64, 66, 67 and three of AC-68…81) by reading and re-running tests; re-run the combined suite and one X2 audit; correct the record (doc only) with an "## Audit" section. If product code changes after qualification, requalify; a documentation-only evidence commit may follow and must name the tested product revision.

---

## 6. Invariants you must not break

1. **Evidence semantics.** A later check is delayed recall after guided review. Never claim mastery, transfer or independence; captions never say "unaided"; prose ratings are self-reported; assisted or model-generated content never counts as learner evidence.
2. **Native owner.** Practice owns Practice records. A recorded later check is one original native Practice event under the original `native_request_id`; replays reconcile content-free under that key; a refusal makes any later write under that key impossible (AC-64).
3. **Current authority at each new action.** Final account, workspace, pilot and source admission before every new Practice transaction, version retries included (AC-68/69); a local claim, old pass, checkpoint or read never authorizes a retry.
4. **One settlement path.** Only the keyed port settles links (AC-71); lock waits are transient, never terminal.
5. **Budget and retry.** OD-17: 61,440 reserved output tokens per account across all workspaces per rolling 24 h; `reserve_usage_result` decides lost / duplicate / budget_exhausted in one transaction. OD-2: bounded automatic retry (< 3 attempts), exhaustion gives a learner-retryable `failed/provider_unavailable`. AC-48(b): no provider dispatch or reservation after withdrawal.
6. **OD-5 erasure priority.** Erasure wins over rollback copies; purge-copy within 30 days (pre-upgrade copy) / 35 days (cold backups); fence-restore before re-enabling; restore blocked on wrong home, invalid identity source, unverified operator record or unverifiable cut; schema v1/v2/v3 preserved.
7. **Revocation intervals (AC-67).** Open from per-member state on each poll; archived workspaces hide review, notice and Continue projections.
8. **Flags default off.** `native_check: false`, `due_notices: "shadow"`, entitlements off; the student seam stays off (OD-22 adult-only).
9. **Privacy.** No learner text, titles or account ids in logs or CLI output (counts, codes, keyed hashes only); log fields pass the per-event allow-list; no wrong-scope exposure.
10. **Attended tutoring unchanged.** No change to Chat turn admission, model selection, tool composition for adults (except the Coworker cron unmount), session stores or Mastery/Practice tutoring; the X7 regression set is in every acceptance run.
11. **Accessibility.** 320 px and 412 px layouts with no horizontal scroll, ≥ 44 px controls, focus management and polite live regions; i18n parity in every locale.

---

## 7. Gates still open before the live canary (operator and owner)

| Gate | What is needed |
| --- | --- |
| X6 | Windows and the portable UCI Cloud Linux run passed `npm run check:fast` on `545566f96`. The qualified Linux T17 run repeats the complete gate and keeps the baseline comparison. Any exception requires explicit owner approval with named paths, risk, scope, expiry and owner. |
| X9 pilot opening record | Named pilot operator; approved Linux T1a deployment; exact revision = the H6 candidate; enrollment dates; stop and restore runbook |
| E9 runbook | Stop control and hard integrity stops; cold-cut procedure for `study-reviews-v1.sqlite3` and each member's `chat_history.db`; manual `study-review-backups.json` inventory at each cold cut (mode 0600, path and SHA-256 per file, owner and workspace for paired Practice backups); purge-copy schedule; fence-restore after every restore before `enabled: true`; disposition of retired cuts confirmed before restore |
| X4 on the real host | Coordinated inventory, purge, fenced restore and a nonempty integrity audit on appropriate copies |
| Host checks | Store lock, WAL journal mode, managed log sinks carry the allow-listed fields, E6 affected cron inventory, E8 baseline on the host |
| E10 | Adult attestation log (member id, method, date, attester) for every enrolled adult; profile age is never proof |
| X3 canary | One consenting adult, one workspace, offers visible for that person, `native_check: true`, reminders in shadow; the live provider reaches ready and the exact check records its original Practice event with provenance; kept as canary evidence and excluded from cohort counts |
| D-6 cohort | Only after X3, X9 and owner approval; 7/14/21 days; ≥30 distinct eligible learner–item checks across ≥5 attested adults, one workspace each; enrollment, measurement and reminder consent distinct; hard stops on duplicate evidence, refused links with committed events, post-revocation writes, wrong-scope exposure and resurrection after restore; report small coverage or incomplete measurement before G3 |

---

## 8. Future directions (planning only; each needs owner decisions before implementation)

The standalone [cross-device Plan](./CROSS_DEVICE_PLAN_2026-11-28.md) traces the current clients, installed web distribution and OS host limits. It pins S2.1 to the canonical one-shot review and coordinated restore and records the platform evidence required for each later slice.

Design A stays: durable work in Responsibilities, consequential effects in the effects owner, educational evidence in Mastery and Practice; the attended turn, suggestion, responsibility, attempt and effect keep distinct owners (ARCHITECTURE §17.7). The durable invariants of §17.8 apply to every later slice: current authority follows each action; one authoritative transition path; a recovery generation includes every native participant; teach from scoped evidence and measure real outcomes; prove the next handoff with a real workload.

### 8.1 Sequence

`S1 (G2 -> X3 canary -> D-6 -> G3)` -> **S2 durable learning work on the parent** -> {S3 students and teachers, S4 host placement and specialist delegation} -> S5 real authorized connector actions -> S6 browser and computer work, takeover, cross-device (ARCHITECTURE §17.5 table and diagram).

### 8.2 S2 in three proofs (next slice after G3)

1. **Canonical one-shot review and coordinated restore.** Move one study review into the canonical Responsibilities ledger (ARCHITECTURE §13.4 "S2: canonical ledger"), preserving command and native-operation identities, frozen payloads through settlement, accepted checkpoints, held usage, exact result links and current cancellation and erasure restrictions. Rehearse coordinated restore of every native participant (study lines, Practice, sources, artifacts, grants, cancellation, erasure) before any recurrence.
2. **One adult standing Practice routine.** Same work kind; explicit expiry and budget; current source and grant revisions; one occurrence identity recorded with admission; shadow observations separate; at most the latest eligible slot in a catch-up window; pause = future starts, cancel = current work, revoke = fences authority. Occurrence oracles for DST, restart and grace.
3. **One source-linked research brief.** Typed stages, durable human input (a question that holds an exact blocker and a replayable answer and releases the lease while waiting), independent verification, partial results and recovery; fixed original outcome identity and exact return across Chat, Continue and Inbox; qualified locally, in simulation, then on one managed remote worker before multi-specialist orchestration.

### 8.3 Backend direction

- **Owner and storage.** Make the single-writer boundary explicit; persist authority observations across restarts; index verification by admission or settlement order (replacing bounded newest-first scans); durable revision and authority history. Before multiple writers or remote execution, prove the S1 invariants at the owner, worker and native store boundaries instead of extending the S1 process lock.
- **Harness (ARCHITECTURE §8).** `deeptutor/core/harness.py` protocols and values only (core purity); typed inputs, versioned checkpoint and output contracts; owner admits work, checks current authority, accepts progress; after owner restart or worker revocation, evidence may close an old attempt but never renew it; parity tests across local, simulated and remote adapters.
- **Placement (§9).** `deeptutor/core/placement.py` values; enrollment and model-blind authentication of workers; egress allow-list; artifact transfer; unreachable-worker semantics.
- **Effects (§10).** `deeptutor/core/effects.py` reviewable action value; read, draft, stage, apply; exact payload, audience and original operation id; unknown outcomes visible for reconciliation. Budgets (§10.5): the three meters (interactive `llm_calls`, the responsibility ledger's fixture units and effect charges, `study_review_usage` tokens) stay separate in storage but emit one common usage leg (`payer_id, account_id, workspace_id, work_ref, attempt_ref, meter, unit, reserved, settled, certainty`) for unified reporting and ceilings; ceilings are enforced by the reserving owner with atomic worst-case reservation; attended chat is reported beside but not charged to agent ceilings.
- **Learner model (§5, §17.7).** `deeptutor/core/learner_view.py`: goals, constraints, assignments, assessed ability, activity, teaching preferences and model inference kept distinguishable with source, revision, purpose and scope; corrections take effect on the next authorized use and survive restore; Mastery links need a real native item, exact objective identity, verified key and deterministic grading; no cross-workspace joins until OD-23.
- **Students and teachers (S3).** Entitlements (`deeptutor/multi_user/entitlements.py`) switched on only after OD-4 (authoritative age source for 16–17 and unknown ages, scope and expiry, grantor authority, consent conflicts, withdrawal), OD-10 (teacher evidence limited to assigned items and the current roster), OD-11 (governed memory correction as a student rollout gate); the first internal authorized action `classroom.share_artifact`.
- **Connectors (S5).** First a read-only authorized course monitor with revision and cursor handling, then one consequential action with lookup and provider evidence; self-reminders as a bounded grant for a verified channel (OD-9).
- **Browser and computer (S6).** Session hosts across handback and replacement attempts; takeover needs proof that agent input has stopped and one authenticated human controls; terminal cleanup proved separately; private sign-in never in model inputs, recordings or artifacts; paired local helper with its own grant and staged file moves.

### 8.4 Frontend direction

- **Nine questions every work surface answers** (ARCHITECTURE §11.1): Why did this appear? What did it use? What will it do? Whose workspace is it in? What is working (with freshness)? What needs a decision? What is safely stopped? How do I reopen the same result? Under which permission, and what can it read? Map them onto Inbox, Continue, Chat and the Coworker panel (§11.2). Keep "Stop reply" (attended turn) and "Cancel work item" / "Stop review" (durable work) distinct.
- **Continuity.** S1 makes a due check reachable from any device through Continue and the notice; S2 adds an SSE feed for work items with exact re-entry by durable revision; S6 adds paired devices and takeover handoff. Results shared into Chat or Continue reference the same durable work revision with a stable identity across replacement attempts.
- **Stale actions and offline** (§11.5). Every command carries an id; receipt lookup recovers an interrupted submission; replays and stale clients see the true state; no resubmit control for a committed command; saved decisions survive reconnects.
- **Learner model UI.** "Why now?", visible source and scope chips, and a correction affordance with provenance that survives restore.
- **Teacher and guardian surfaces (S3).** Separate views gated by entitlements; guardians default to grant status and activity controls; teachers see only permitted evidence.
- **Takeover UI (S6).** Watch from a phone, take over on a laptop with verified control, hand back, reopen the result; contact-lost and cleanup states shown truthfully.
- **Quality bar.** 320/412 px with no horizontal scroll, ≥ 44 px targets, keyboard-only flows, polite live regions for own actions, safe Markdown/math rendering, i18n parity with natural register, generated contracts kept in sync (`contracts:check`), `web/.dependency-cruiser.cjs` layering.

### 8.5 Before widening any slice

Map each earlier Coworker commitment (durable identity, continuity, multi-specialist work, reusable skills, voice, linked surfaces, persistent hosted browser return; `spec/egm/persistent-personal-agent/`) to a named slice or a later decision. Set owner availability and recovery expectations separately from worker placement. Bring the §16 later-slice decisions (OD-4, 8–13, 15, 18, 19, 23) back to the owner with the S1 evidence.

---

## 9. Report format the owner expects

Return a short report with: the latest pushed milestone and the exact candidate SHA (verified with `git ls-remote`); the integrity fixes and the exact tests that prove them; test commands and outcomes; outstanding baseline and operator gates; the next concrete action. Keep implementation status, exact-candidate fixture evidence, the live canary and the measured pilot separate. Keep the full evidence in `S1_VERIFICATION_RECORD.md` and `S1_IMPLEMENTATION_NOTES.md`.
