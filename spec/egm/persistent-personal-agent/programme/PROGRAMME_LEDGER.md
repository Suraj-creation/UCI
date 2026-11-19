# AVEN programme ledger

Last updated: 2026-11-19 (closed N8 computer evaluation). Branch `work`. This ledger records status and sequencing; it replaces neither owner decisions nor linked evidence. Historical results remain historical; broader qualification blockers are explicit.

## 1. Current state

| Item | Status | Evidence |
| --- | --- | --- |
| Checkout | `C:/Users/Govin/Desktop/deeptutor/DeepTutor-work`, branch `work`; recovered by safe fast-forward from `9e441321e` to remote `c6d126c07` before N3 fixes | [N3 results](../implementation/slice_03_results.md) |
| Slice 1, responsibility tracking | Implemented; whole-slice review and correction review **approved**, 0 open load-bearing findings | [results](../implementation/slice_01_results.md); private `slice-01-final-fix1-review-2026-11-12.md` |
| Companion C1–C6 | Implemented; independently reviewed and approved; exact `npm run check` passes at `2fca465b` | [delivery record](../implementation/companion_interaction_delivery_2026-11-14.md) |
| Slice 2 (N2) | Implemented and reviewed synthetic handoff; no real execution | [results](../implementation/slice_02_results.md) |
| Slice 3 (N3) | Implementation, independent fix review, contracts and results complete; Linux qualification deferred by owner; companion browser gate failed | [results](../implementation/slice_03_results.md) |
| N4 trusted fake effects | Implemented and independently reviewed; Windows native17/17 and browser2/2 pass; broader frontend/legacy qualification blockers remain | [N4 results](../implementation/slice_04_results.md), [source review](../implementation/slice_04_implementation_review_2026-11-16.md) |
| N5 offline U2 evaluation | Implemented; four real Windows specialist processes exercised through desktop and mobile owner restarts; no live research or human acceptance | [N5 handoff and evidence](#n5-offline-u2-implementation-handoff--2026-11-19) |
| N6 closed occurrences and delivery | Implemented and verified on Windows; synthetic triggers and owner-only notices; N4 exact approval for each fake send | [N6 results](#n6-closed-occurrences-and-delivery--2026-11-19) |
| N7 governed memory and artifact lifecycle | Implemented in a fresh closed evaluation. Desktop and Pixel 7 passed the native owner workflow. | [N7 results](../implementation/slice_07_results.md) |
| N8 closed computer evaluation | Implemented and independently reviewed on Windows. Desktop Chromium and Pixel 7 emulation passed the owner workflow. N7 approval remains separate. Whole Scenario C remains open. | [N8 results](../implementation/slice_08_results.md) |
| N9 and operations | Planned. N7 includes a qualified local inspection cut. | §3–4 |
| Evidence recovery | All five continuation/Slice 2/Slice 3 archives are tracked and CRC-verified; extracted `.superpowers/` evidence stays ignored | [N3 results](../implementation/slice_03_results.md) |

Open owner items carried from the companion delivery, none of which blocks the next design:

1. Amendment 07 (`web/features/companion/lazy.tsx` and the busy-read retry) is not individually approved.
2. Companion evidence for C5, C6 and later fixes is from Linux and Chrome for Testing 153, not the pinned Windows toolchain.
3. A small set of accepted minor issues.
4. No merge or deployment has happened.

## 2. Governing constraints (navigation only)

D01–D14 and their follow-ups govern and are not reopened: one canonical parent authority; one deployment-wide SQLite ledger owned by one process; workers never open storage; stop-confirmed single-host recovery; one arbitration boundary `G`; no network call inside a ledger transaction; unknown effects stay unknown; bounded specialist envelopes; one learned-memory write owner; shared account ceilings; HTTP commands and reads plus SSE changes as the public responsibility interface; coordinated backup and restore. Records: [`drafting/decisions/`](../drafting/decisions/), [`drafting/owner_decisions.md`](../drafting/owner_decisions.md).

## 3. Capability status

Status values: **Done** (implemented, reviewed, evidence recorded), **Designed** (reviewed plan awaiting approval), **Not started**.

| Capability | Requirements | Status | Slice |
| --- | --- | --- | --- |
| Responsibility admission, controls, receipts, history | CAP-01, LOCAL-W01/02, D01/D03/D08 | Done (tracking only) | Slice 1 |
| Chat-and-voice interaction surface | CAP-08 (web only) | Done | Companion |
| Failure-case fixture catalogue | feeds B, B-LR01–04, D, E | Research artefact written 2026-11-15 | N1 |
| Planner handoff: worker claim, attempt, checkpoint, recovery (synthetic) | CAP-01/04, LOCAL-W06–W09/W11 (canonical half), B-LR01/03 display, D03/D05/D07 | **Implemented**; backend independently reviewed (0 critical, 0 important open); awaiting owner inspection | Slice 2 (N2) — [results](../implementation/slice_02_results.md) |
| Whole-parent accounting and reservations | D10, LOCAL-W12, GF-06 | **Implementation complete**; A–F independently reviewed with 0 open production findings; Linux qualification deferred by owner; companion browser regression remains open | N3 — [results](../implementation/slice_03_results.md) |
| Effect intent, exact-action approval, unknown-outcome reconciliation | CAP-06, D, B-LR02/04, D06/D13 | **Implemented fake/native slice**,0 open Critical/Important/Minor source findings; qualified scope and blockers recorded, no production/live-provider claim | N4 — [results](../implementation/slice_04_results.md) |
| Research assignments, evidence, challenge, artifacts (U2) | CAP-03, A, LOCAL-W13–W18/W20 | **Implemented and exercised in the closed fixture**; live acquisition, broader audience/delivery and real-provider qualification remain open | N5 — [evidence](#n5-offline-u2-implementation-handoff--2026-11-19) |
| Isolated computer, browser, files, takeover | CAP-05, C | **Implemented in the closed Windows worksheet evaluation**. No live web, native desktop, terminal, or persistent-profile handback qualification. | [N8 design](../implementation/slice_08_design.md), [N8 results](../implementation/slice_08_results.md) |
| Proactive schedules, events, attention | CAP-07, E, D09 | **Implemented in the closed fixture**; live monitoring, external delivery and whole E/F qualification remain open | N6 — [results](#n6-closed-occurrences-and-delivery--2026-11-19) |
| Governed memory and artifact lifecycle | D11/D12, GF-08 | **Implemented in the closed fixture** with exact owner approval, scoped recall, correction, expiry, deletion and withdrawal | [N7 results](../implementation/slice_07_results.md) |
| Authenticated multi-surface continuity | CAP-08, G, D13 | Not started | N9 |
| Backup, restore, monitoring, rollout | D14, OPS rows | Not started | Operations |

Acceptance scenarios A–G remain **not run** as whole scenarios. The slice results above identify the scoped checks that were executed; the [Slice 1 acceptance delta](../acceptance_plan.md#slice-1-implementation-delta--2026-11-12) remains historical.

## 4. Dependency-ordered roadmap

Each slice follows the Slice 1 pattern: design, independent review, exact-plan owner approval, separate coding go-ahead, implementation with tests first, independent implementation review, results record. The order below is the working sequence, not an approval.

| Order | Slice | Depends on | Owner gates expected |
| --- | --- | --- | --- |
| 1 | N1 fixture catalogue | none | none (research) |
| 2 | Slice 2 (N2) synthetic planner handoff | Slice 1 | private worker channel; worker credential; stop evidence; parent state while planning; fixture limits |
| 3 | N3 accounting | Slice 2 | ceiling scope and numeric policy inputs |
| 4 | N4 effect path on a fake provider | Slice 2, N3 | D06 final ordering; D13 operation matrix |
| 5 | N5 research and U2 | N2 private leases and checkpoints, N3 shared account ceilings, N4 native authorization and dispatcher binding | Closed fixture verified; live provider, attributable spend cap in a stated currency, allowed egress and non-fixture challenge still require approval and qualification |
| 6 | N6 occurrences and delivery | N2 recovery, N3 ceilings, N4 original-operation delivery; N5 can supply a bounded workload | D09 standing admission, monitoring scope and attention preferences; occurrence identity is distinct from parent identity, and delivery needs its own receipt and no-blind-resend recovery |
| 7 | N7 governed memory | N2 ledger/recovery, N5 artifact versions and provenance, D14 coordinated backup | D11 single memory writer and D12 record lifetimes; verify consent, scoping, retention and deletion; fixture assumptions and artifact contents are not authoritative personal memory |
| 8 | N8 isolated computer | N4 effect/capability gate, D04 bounded execution; stronger isolation is a prerequisite for unsafe-to-run N5 extensions, not for the local fixture | Provider, image, supervisor, egress, takeover and cleanup; test at the OS boundary, not just with an audit hook |
| 9 | N9 surfaces | N4 exact-action approval, N6 occurrence identity/delivery, N7 retention where shared history is exposed | D13 native authority/policy on each surface, selected audiences, revocation and cross-surface continuity; links provide no authority by themselves |
| 10 | Operations and rollout | all | release boundary |

## 5. Reference repositories

| Repository | Research pin | Upstream HEAD on 2026-11-15 | Change since pin |
| --- | --- | --- | --- |
| OpenDots | `46eaf96c9e38` | `0e706ab3686f` | README only |
| OpenMuse | `a4944f4c471d` | `7771e2db03a4` | Renamed to OpenFuse with legacy-name fallbacks; no change to claim, lease, approval or receipt behaviour |
| OpenDuet | `edb912666beb` | `b32ec102d5ca` | README and onboarding text only |

Detail: [research/2026-11-15](../research/2026-11-15/README.md). The 2026-11-13 [capability synthesis](../research/2026-11-13/capability-synthesis.md) remains the capability map.

## 6. Open owner gates

| Gate | Where | State |
| --- | --- | --- |
| Slice 2 design decisions S2-D1 to S2-D4 | [receipt](../implementation/slice_02_owner_decisions_2026-11-15.md) | **Decided 2026-11-15** (all four as recommended) |
| S2-D5 fixture limits | [Slice 2 design](../implementation/slice_02_planner_handoff_design_2026-11-15.md) | Decided with the plan |
| Slice 2 coding go-ahead | owner instruction in session, 2026-11-15 | Given; plan not separately reviewed by owner instruction |
| Slice 2 delivery inspection | [results](../implementation/slice_02_results.md) | Awaiting owner; fixture limits already confirmed by S3-D3 |
| S3-D1 payer scope, S3-D2 fresh-only levels, S3-D3 fixture numbers | [receipt](../implementation/slice_03_owner_decisions_2026-11-15.md) | Decided 2026-11-15; unchanged |
| N3 resumption, review fixes, records and push on `work` | owner-supplied resumption brief, 2026-11-16 | Authorized; no N4 work |
| N3 execution environment | owner instruction, 2026-11-16: continue on this machine, change later | Decided: finish/deliver on Windows now; defer Linux qualification, without waiving it |
| N3 final Linux process/browser qualification | [results](../implementation/slice_03_results.md) | Deferred by owner; Linux-only gates NOT RUN |
| Companion browser regression gate | [results](../implementation/slice_03_results.md) | Open: two login/launcher failures on this Windows run; cause unresolved |
| N4 D06/D13/recovery policy | [S4-D1–D3](../implementation/slice_04_owner_decisions_2026-11-16.md) | Resolved: guarded approve-and-run, per-action native approval, eight protected inside48 |
| N5 live research and release | [N5 handoff](#n5-offline-u2-implementation-handoff--2026-11-19) | No live provider, spend, public-web egress, external delivery or generalized research authorized; inherited host/runtime release blockers remain open |
| N6 authority and release | [Closed N6 boundary](../execution_and_security.md#closed-n6-evaluation-boundary) | Owner approved synthetic triggers and owner-only in-app notices with unchanged N4 exact approval for every fake send. No live source, unattended outbound send or external audience was authorized. |
| N7 production lifetime, erasure, audience and recovery | [N7 design](../implementation/slice_07_design.md) | Per-class production durations, whole-responsibility deletion, wider audiences and writable cross-store restore remain open. The closed synthetic fixture requires a separate exact approval for each learning operation. |
| N8 runtime and scope widening | [N8 design](../implementation/slice_08_design.md) | The owner authorized the closed synthetic fixture. Broader workload, production image/supervisor, credential scope, egress, persistent handback and rollout are open. |
| Companion amendment 07, environment sufficiency, merge | companion delivery record | Awaiting owner |

## 7. Log

- 2026-11-15: ledger created. Private evidence restored locally. Upstream pins rechecked. N1 catalogue and Slice 2 design drafted. No product code changed.
- 2026-11-15: Slice 2 design independently reviewed twice (reject, then approve with changes); revision 3 written. Owner selected S2-D1 to S2-D4 as recommended.
- 2026-11-15: Slice 2 implemented in nine tasks (`6b73759..c14d7ce`), with real-process and browser evidence, an independent backend review and a fix round. Results recorded.

- 2026-11-16: safely recovered remote `work` from clean `9e441321e` to `c6d126c07` (53 commits); all five evidence archives CRC-verified/restored; no prior-provider agent session resumed or partial tracked fix work present.
- 2026-11-16: N3 A–F fixes implemented at `5838613a08f4e0d8171a581b1ce6f6a9e8f6d2c2`; setup constraint/copy, bounded capacity evidence, original-instance final reporting, payer excess CHECK, pin refusal and verifier receipt/closure checks reconciled with contracts/inventory H061–H069. Fresh independent fix review: 0 open Critical/Important/Minor production findings; its additional recovered-claim identity issue was fixed and re-verified.
- 2026-11-16: controller full responsibility/architecture: 688 passed, 23 skipped, 9 failed; API: 1,133 passed, 23 skipped, 11 failed. All failure selectors reproduced on the recovered base in bounded subset comparisons. Architecture OK; import-linter 5 kept/0 broken; contracts check passes. Post-commit focused N3 check: 40 passed.
- 2026-11-16: exact full `npm run check` passes with 2 Vitest workers / 3,072 MiB Node heap: Node 1,338; Vitest 1,274 in 179 files; lint 0 errors; build and every unchanged route budget pass (`/co-writer` 317/320 KB, root shell 295/390 KB). Initial resource-exhausted attempt is separately recorded as aborted.
- 2026-11-16: seven required harness phase attempts recorded separately: handoff fails in model group (107 passed/1 skipped/6 failed); accounting 43 passed/1 failed; accounting-process NOT RUN (Linux); original browser passes 2/2; companion-browser fails 2/2 at login/launcher (unresolved); handoff-browser and accounting-browser NOT RUN (Linux). Owned process cleanup verified.
- 2026-11-16: corrected independent numerical oracle rerun by controller over 285 seeds/28,500 nominal iterations: zero violations/discovery disagreement; tamper probe refuses three alterations and opens unchanged control. Original fuzzer's ineffective discovery assertion is explicitly corrected, not retrospectively claimed valid.
- 2026-11-16: [N3 results](../implementation/slice_03_results.md) and refreshed [handoff](../implementation/SESSION_HANDOFF_2026-11-16.md) record all counts, provenance, limits and residuals. Owner instructed: "for now do over this machine later i will change"; deliver now on Windows, Linux qualification deferred. N3 implementation/records are complete under that deferral; full qualification is not claimed. N4 is next planned only, not started. AVEN still executes no real user work (`waiting / execution_unavailable`, `execution_supported=false`).


## 8. N4 resumption — 2026-11-16 (qualification in progress)

The owner's N4 mandate and [S4-D1–D3 receipt](../implementation/slice_04_owner_decisions_2026-11-16.md) supersede the older table's “N4 not started” status. The choices are guarded native approve-and-run, exact approval for every supported fake message/document, and eight recovery units protected inside payer48. Work stays on `work` from `a4b251ec2`; reviewed design documents were committed at `7bd35d0af` before implementation.

The bounded fake-effect vertical slice, original-operation recovery, combined N3/N4 accounting, selected-parent current/historical native UI and Windows-native process/browser harness are implemented. [Results](../implementation/slice_04_results.md) owns all intermediate failures, exact final-source gates, source-review closure and delivery identifiers. Source-review clearance is conditional on the complete gates. Native and UI regressions preserve failed earlier runs; no previous-version pass is relabelled as final-tree evidence. The observed Windows lazy-import process and typed no-apply503 recovery path are concrete in-progress corrections.

Owner policy selection is complete; engineering corrections within that selected boundary do not require another policy round. Linux-only qualification remains deferred by the owner, not waived or passed. Prior companion login/launcher/release and operations/restore/hardware boundaries remain open. Parent lifecycle stays tracking-only and N4 exercises only the fixed fake receiver; N5 is not started.

## N4 verified implementation closeout — 2026-11-17

This dated entry supersedes the earlier N4 in-progress status, while retaining historical failures. The selected fake-provider path is implemented in commits `7efcc03080cad3e6790d4808cce1a8e92d7368db` and `4b1c6f1315db29d4d3f7dba9f560dce99b5f97b4`. Current85-file source-set `c13c8c5a4364c0bba835c7d39e2386928c861e6d18f81905f7efbeb1be258ebf` has independent source approval with0 open Critical/Important/Minor findings. Exact outcomes and boundaries are in [N4 results](../implementation/slice_04_results.md).

All130 N4-file cases pass inside the full backend run; public `effects`113/113, Windows native17/17 and desktop/Pixel7 browser2/2 pass. Existing interface/DDL/turn hashes, architecture/imports, lint/localization, production build and all unchanged budgets pass. Full backend832/23 skipped/9 failed and API1,133/23 skipped/11 failed retain all baseline-reproduced Windows/optional failures. Exact full npm checks remain failed, last1,317 pass/1 unresolved settings-test timeout; separate stages are not relabelled a full pass. Legacy lifecycle browser and companion qualification also retain their actual failures. Linux-only qualification is deferred, not waived.

The offline native-to-fake-effect diagnostic passed. Exactly one authorized Azure SDK request returned HTTP400 before producing a draft; retries were disabled and no second request was made. No live product provider, real user effect, N5–N9, merge or deployment was activated. Parent lifecycle remains `waiting / execution_unavailable`, `execution_supported=false`. Individual N4 acceptance IDs and the broader COMP01 blocker are recorded without closing whole A–G scenarios or real-provider requirements.


### Observed N4 delivery — 2026-11-17

Source and verification records were normally pushed to `origin/work` through `be42e5d8c21e68281a2f426df8d6c82f30336833`; remote/local/upstream equality and a clean working tree were observed at2026-11-17T03:45:36Z. This documentation-only receipt retains all qualification blockers and changes no executable source. N5–N9, main merge and deployment remain unstarted.

## N5 offline U2 implementation handoff — 2026-11-19

**Outcome and scope.** AVEN remains one user-owned responsibility with durable state, not a chat transcript or a set of autonomous child parents. N5 uses N2 attempt/fence lineage, N3 shared ceilings and N4's native authority/dispatcher boundary to carry a decision from assignment through evidence, challenge and delivery without losing completed work. The [U2 workload](../u2_workload_decision.md), [execution and security contract](../execution_and_security.md), and [reference synthesis](../research/2026-11-13/capability-synthesis.md) remain the governing inputs. The reference dossier already records source-level claim/lease, receipt and interruption behavior in OpenDots, OpenMuse and the OpenBot copy bundled with OpenDuet. This slice takes the durable attempt and mediated control patterns, not lease-expiry takeover of the owner, process-local task authority, blind retry, or broad worker privileges. No reference code or dependency was vendored or executed.

**Implementation.** A fresh level-5 evaluation store opts in at `data/system/aven-u2/u2.json` through an exact store/authority, effects-policy and frozen-corpus binding. Levels 1–4 are not migrated. The native owner can start/read the study, recover its original receipt and download retained files; existing pause/resume/cancel and account-access checks continue to apply. The single SQLite owner keeps the run, stages, worker incarnations, fences, reservations and immutable output versions. The learning and access specialists run in parallel, followed by synthesis and a separate deterministic challenge. Workers receive only their signed assignments and cannot open the ledger, invoke arbitrary tools, send effects or use a provider. The fixture has two shared execution slots per payer, a 30-second monotonic attempt lease, a 300-second run deadline, two attempts per stage, and fixed payload and retained-byte bounds; provider calls, tokens and paid actions are zero. Stop-confirmed restart preserves the accepted track and interrupts the outstanding attempt; an old holder cannot finish after replacement. Reads and downloads require the native owner/workspace/context, not possession of an artifact URL. The four files are published together with SHA-256 manifests. Their verification labels separate artifact production, mechanical checks, deterministic substantive confidence, owner download and human acceptance. The retained comparison uses Requests, HTTPX and `urllib.request` under disclosed synthetic learner assumptions; it is not a current personalized or accessibility-qualified recommendation. General parent execution stays `waiting / execution_unavailable`, `execution_supported=false`.

**Acceptance coverage.** API and workload tests cover the original receipt and conflicts (LOCAL-W01–02), closed assignments and provenance (W03–05), recovery without repeating completed work and stale-holder denial (W06–09/W11), shared limits/expiry (W12), parsable owner-only files and audience denial (W13–14), cited/unknown claims and the substantive challenge (W15–18), and distinct assurance/delivery states (W20). Existing native pause/cancel and guarded receipt lookup are exercised, not broader audience changes or notification delivery (partial W19). No effect ambiguity is introduced by N5; unknown-effect resolution (W10) is exercised by N4, not a live provider or a U2 external effect. Whole A–G, real-device accessibility, hardware/power-loss and hostile-worker isolation were not run.

**Candidate and results.** Windows 11 x64, CPython 3.13.15 with SQLite 3.53.1, Node 24.14.1 and Playwright 1.57.0/Chromium 143. The candidate is the local `work` diff against `129088aa138a6f2ffa11c8e4b5ef5cfbd1bfbad0`. Its 62 changed/new files under `deeptutor/`, `scripts/`, `tests/` and `web/` have aggregate SHA-256 `97280212c9caa58742aae7cf166e54cfafbf6075e59d53a7ec0a21cd659e9c17` (raw-byte file SHA-256s, ordinal path order, concatenated `path<TAB>sha256<LF>` records). No commit, push, merge or deployment for N5. Use the qualified interpreter at `C:/tmp/aven-n3/venv/Scripts/python.exe`; the system Python 3.12/SQLite 3.49.1 correctly refuses verifier preflight.

| Gate | Observed result |
| --- | --- |
| `verify_responsibility_slice.py --phase u2-browser` | 2 expected / 0 failed, skipped or flaky (71.73 s of Playwright; started 2026-11-19T12:19:10.722Z). Desktop and Pixel 7 emulation both kept the same parent and original receipt, kept learning #1, recorded `owner_restart` on access #1, accepted access #2 under a new holder, then accepted synthesis and challenge. Both verified bytes and digests for all four files, parsed CSV and JSONL, and denied an unrelated account. Four distinct specialist PIDs survived two stop-confirmed owner replacements and were reaped on exit; all 1,078 snapshotted web inputs were unchanged. No native effect/process operation or external delivery; fake receiver journal header only. |
| Focused `pytest` | 71 passed (32.19 s): three `test_u2_*.py` suites plus `test_accounting_ledger.py`, `test_handoff_compat.py`, `test_http.py` and `test_integration.py`. Used fresh isolated qualified storage; a direct run without `DEEPTUTOR_HOME` had failed at fixture setup. |
| Architecture and contracts | 101 Python architecture tests passed (32.56 s); custom checker, 5 import contracts, `npm run architecture:check` and `--phase contracts --check` passed. |
| Frontend focused | 6 U2 Vitest tests passed (12.39 s); typecheck, changed-file ESLint and localization checks passed. Existing localization fallback/literal notes remain. |
| N4 native regression | `--phase effects` passed 113/113 in isolation (28.12 s). The preceding concurrent run had 112/113: the exact-approval race returned an unfinished 503 instead of the expected 409. Earlier `--phase effects-process` passed 17/17 (221.67 s); not rerun after the final non-behavioral N4 edits. |
| `vitest run --maxWorkers=1 responsibility-` | 73 assertions passed, exit 1 for three unhandled React `act` warnings from the existing N4 effects section test. Same three warnings reproduced at the unchanged Git base (68 assertions passed). |
| Broader backend survey (earlier iteration) | 751 passed / 23 skipped / 12 failed before three legacy exact-contract expectations were updated. The other nine were reproduced at the Git base in a bounded Windows subset; full-suite pass is not claimed. |

Evidence is local/private, not checked in. The passing report and downloaded artifacts are under `C:/Users/Govin/AppData/Local/Temp/aven-browser-evidence-0s0ha28b`. SHA-256: `playwright.json` `aa6c9565009f9c5ad2555ee48ed3899f447a1f89e5926a51cb96e0ccc8a741c3`; `u2-worker-observations.jsonl` `14bc7b85d1699630ab03f90cd2dd920e50b138ab8457c5aed950e19696a4ec3a`; `u2-worker-processes.jsonl` `3a484d7c8b067eb5586162299c84e1afd801b00a36e2d44ec224ef6233a30860`; `receiver.jsonl` `3b4141ad46262e09daca580f6e65bcefbb372b191e1c343f77494bb6ee1dc75a`. JUnit files: `C:/Users/Govin/AppData/Local/Temp/aven-n5-gates-pl1ilgy9/{n5-gates,architecture}.xml`; earlier N4 process run `C:/Users/Govin/AppData/Local/Temp/aven-effects-process-report-det9kjt9/pytest.xml`.

The first four-process browser attempt exposed terminal handling of ordinary listener contention. Independent review found that a replaced holder could re-register and that a native context lookup outage could hold up other workspaces. Recovery now tolerates bounded congestion, distinguishes same-owner retirement from a new owner incarnation, and skips failed candidates within the bounded scan. The regressions pass; this is not independent production sign-off. Later browser attempts recorded one expiry of the deliberately held access lease under test load (1/2) and an obsolete ordering assertion (0/2). The browser harness now starts that lease after the learning checkpoint so it measures restart rather than fixture timing. The separate API test verifies both specialties have concurrent live claims and occupy exactly two slots with no production lease or ordering change.

**Next decisions, not implementation.** Keep N5 opt-in until the owner approves live provider, currency, hard cost attribution, allowlisted egress, evidence/licensing policy and access/delivery scope. The Windows audit guard is not an OS sandbox. Before release, qualify process isolation and stop evidence on the target platform, Windows ACLs where applicable, hardware/restore and operations, real-source challenge, and the inherited N4/companion blockers. The prior one-off Azure HTTP 400 was not repeated. N6–N9 have no runtime changes; use the dependency order in §4 rather than putting schedules, memory writes, a browser agent or cross-surface grants into U2.

### N5 final review and verification — 2026-11-19

The earlier candidate and results are retained above. Two independent delivery reviews found eight issues. Bounded discovery now advances and wraps across unavailable workspaces; a lost-claim replay rechecks the monotonic lease after native authorization; the run deadline cannot outlive the evaluation cutoff, and inspection distinguishes lost execution authority from retained reservations without mutating them. Reviewed native `GET /api/responsibilities/v1/responsibilities/{parent}/u2/{run_id}` keeps prior scope attempt metadata accessible from its original receipt, without a cross-owner listing or checkpoint body. The browser requires an owner click to retry the same saved start with its original scope and control versions, labels progress with its last observation time, and matches both byte length and SHA-256 before saving an artifact. It declines downloads if browser hashing is unavailable. The frozen corpus is now `u2-python-http-v2`: citation URLs and the paraphrase hash scope are explicit; unrecorded retrieval data and attempts are null, not inferred from the cutoff.

The 62 reviewed source/test/contract paths have raw working-copy SHA-256 `d05da236f851b22c7dc015cfa88fb9cf095ea6e521ac0be978d21340fc2c4596` and Git-normalized byte SHA-256 `4794e84a21c9570a13e96a90a2af5c5dee016b7161e116a284a5a3459ff0bc7b`, using the manifest algorithm above. Fresh source-bound Windows gates on the same qualified runtime:

- `python scripts/verify_responsibility_slice.py --phase u2-browser`: 2/2, no skips or retries (76.37 s; started 2026-11-19T13:02:14.622Z). Desktop lost the first start before it reached the owner and recovered with one deliberate, byte-equivalent command body. Desktop and Pixel 7 emulation both preserved the accepted learning checkpoint across a confirmed owner stop, retried the interrupted access stage, checked the original receipt and scoped history, validated all four downloads, and denied an unrelated account. Four workers survived both replacements; every test-owned process was reaped; 1,078 web inputs were unchanged. No native effect, provider action or browser egress.
- The focused qualified `pytest` suites listed above passed 76/76 (37.52 s; same `--confcutdir=tests/responsibility/ --require-qualified-storage -p no:cacheprovider` flags). The earlier combined review runs each had 75 passes: one had a restart `operation_unfinished` timeout that passed in isolation, and one saw stale generated schemas while the review changed field descriptions. The serial final run passed after regeneration. `--phase effects` passed 113/113 (30.65 s), and `--phase contracts --check` passed.
- Independent frontend rerun: `vitest run --maxWorkers=1 tests/responsibility-u2.spec.tsx` passed 18/18, including old receipt-only entries, refusal to retry across authority changes, and rejecting corrupt same-size bytes. Typecheck, changed-file ESLint and localization checks passed. No full-suite or unrestricted release pass is claimed.

Retained private browser package: `C:/Users/Govin/AppData/Local/Temp/aven-browser-evidence-jwh7wjmk`. SHA-256: `playwright.json` `dac8952ee774ccdbc46cdd3530fdf703a019a8364c277a1626213717608fec39`; `u2-worker-observations.jsonl` `374ed8c4f728b7562fab13755ce918d03aa54a53c7e4bbf9fb98eb289ca1649e`; `u2-worker-processes.jsonl` `fbfe3fae5206f079f9fe553c89336a22af88187a8f9d296a1d01ace197a79a13`; `receiver.jsonl` `3343857808ce1a8e5428bad157e0a6cb2ba3afd71d056a085393d9ff42414b98`. Focused JUnit: `C:/Users/Govin/AppData/Local/Temp/aven-n5-reviewed-gates-hxjpy7qg/focused.xml`, SHA-256 `7771b7a7a72670aa2598fcb5e29d79c08e7d9362c3feb6a837ce7a71b3b900c6`. Browser downloads, logs, screenshots, credentials and runtime storage are not checked in.

### Observed N5 delivery — 2026-11-19

The scoped N5 implementation and verification record are in `370a0cf00c5db9262bf1246fa4f1a0543dd8685e`. The normal push to `origin/work` succeeded. At `2026-11-19T13:05:12.3096425Z`, local HEAD, configured upstream and the live `refs/heads/work` all matched that commit, and there were no staged, unstaged or untracked changes. This follow-up is documentation-only. N5 establishes a recoverable workload with owner-scoped outputs, not authority for N6 standing triggers, monitoring or notifications. No main merge, deployment or live provider use.

## N6 closed occurrences and delivery — 2026-11-19

**Implemented scope.** The owner approved the [closed fixture](../execution_and_security.md#closed-n6-evaluation-boundary). One existing ledger and owner govern versioned named/reusable grants, canonical schedule/event/context slots, scoped U2 runs, and separate owner notices and receipts. The fresh level-6 binding at `data/system/aven-occurrences/occurrences.json` requires an injected synthetic clock and the exact N5 binding; levels 1–5 are not migrated. A reusable grant matches the same owner/workspace and accepted scope and cannot admit the same opportunity twice across attachments. It never creates a new parent. The fixture permits at most three admitted uses per grant, 24 lifetime parent attempts in the level-6 profile only, and existing combined payer limits. Stale or overlapping work is refused; first claim cannot outlive its slot grace; two consecutive blocked occurrences require an explicit resume without resetting consumption. Quiet hours can defer a notice, and a per-account daily cap can suppress it. A read is not acknowledgment. Output work, in-app availability, acknowledgment and the fake receiver's original disposition are separate.

**Review closure.** Two fresh reviews found ordinary command capacity could lock out revoke, reusable attachments could admit the same opportunity twice, manual starts could overlap, stale fake links could appear freshly accepted, and clock rollback could backdate notice availability. They also found missing exact draft verification at the link and a deadline recheck gap after final authorization reads. Regression tests cover the fixes: protected stop receipts independent of the synthetic clock; stable cross-attachment deduplication; shared overlap/expiry checks; original receipt versus fresh eligibility; no notice predating its observation; immutable destination/digest binding; and real wall/monotonic cutoff checks for sends and original lookups. Review is for this closed scope, not independent production sign-off.

**Verification.** Windows 11 x64, CPython 3.13.15 / SQLite 3.53.1, Node 24.14.1. The candidate is based on `bdc9e4fe3eadd1546731ab22a5fab94bbaa73e6e`. Source/test/contract aggregate: 41 paths, raw SHA-256 `bbdc2d13eff25dd064b788b75027cda007a37c785333b160476978401fc2abcb`, normalized Git bytes `302283c850a3ac8b9f9495196d525e85a3418dc4951be4dc33300006dfe32e77`, using the manifest algorithm above. The browser fingerprint is `dafebfb73359014ec3bcb795e0677023d0f874075916913917b9f7ed91778298` over 40 paths. The subsequently added diff to `tests/responsibility/test_integration.py` only checks the API inventory and required reviewed-context headers and was not a browser input; excluding that one test recovers the exact browser fingerprint.

- `python scripts/verify_responsibility_slice.py --phase n6-browser`: **2/2** (135.65 s; start `2026-11-19T14:41:25.403Z`), desktop Chromium and Pixel 7 emulation. Desktop used an authenticated native event, mobile the clock-driven schedule. Both preserved an accepted learning checkpoint across stop-confirmed owner replacement, retried only interrupted access, checked the original receipt, verified all four artifacts, enforced the grant cap, denied an unrelated account and exercised quiet deferral and explicit acknowledgment. Desktop prepared one notice, approved the exact N4 payload and recovered the lost fake outcome by original-operation lookup: one receiver invocation, one committed fake effect, no resend or work regeneration. Four workers survived both replacements; all test-owned processes were reaped; 1,080 browser source inputs stayed unchanged. Native outbound/process counters and browser egress were zero.
- Final qualified focused `pytest`: **157/157** (73.59 s), including the N6 policy/store/HTTP/deadline suites, U2 reuse and N5 worker/workload/API, legacy HTTP, integration, accounting and handoff compatibility. Used fresh isolated homes with `--confcutdir=tests/responsibility/ --require-qualified-storage -p no:cacheprovider`. `--phase effects`: **113/113** (30.24 s). Generated contracts and Python architecture checks passed. Frontend: **17/17** focused Vitest, TypeScript, changed-file ESLint, six-locale parity and dependency boundaries.
- Intermediates remain failures, not passes: one browser warm-up stopped before Playwright with a timeout and concurrent locale edit; the next stopped in both projects at outdated selectors. A prior combined backend run had 113 passes plus the expected old level-range assertion and a timing-sensitive N5 `operation_unfinished`; the next had 156 passes plus the exact old API inventory. The level-range and inventory assertions were updated for the three additive routes and fresh level; the serial final focused run passed. Existing broader suite, companion and OS qualification limits remain.

Private retained evidence: `C:/Users/Govin/AppData/Local/Temp/aven-browser-evidence-jw00pmg1`. SHA-256: `playwright.json` `6e7c433d8070215689a5d086516d35a13892156baf40f51baf9d4c2f9ba0bc84`; `u2-worker-observations.jsonl` `82f15c8dede350cdb4d79cb8a0a405f738816dad9bac84d0aede41677ab5ed7d`; `u2-worker-processes.jsonl` `894f42ac5ac148c0eac3f43c8e689defd41d630adeb11e6caa63c156923cd0cc`; `effects-receiver-state.json` `716195cbd2952187f86a16ee150c4ade7b340df4cd0e9f05a4454d11b0dc1f20`; `handoff-fixture-summary.json` `c6e641d2f8920f8ccc7524d9d4083d215a5adc3706e4cfcdd5c796da63cda52f`; `receiver.jsonl` `8b3b1e13422ff96ae7982d9a08153473ac24891073cab3684624bea508e08cc7`. Focused JUnit: `C:/Users/Govin/AppData/Local/Temp/aven-n6-gates-9mmqbv8j/pytest.xml`, SHA-256 `070ca54ac17be6ff6e620900a69d18b26792be208e903ad1dcf65096cc9ab18f`. No runtime DB, credentials, logs, screenshots or downloads are checked in.

**Next boundary.** No live monitoring, general contextual scanning, production schedules, external delivery, cross-surface authority, deployment or main merge. Whole E/F, real-device assurance, stronger Linux isolation, ACL intent, power loss and coordinated restore/operations are still open. N7 can consume the retained result and notice identities but must not turn them into personal memories or apply deletion policy implicitly. N8 must preserve the final capability/approval boundary; N9 requires separately qualified actual audiences, linking and revocation. General parent execution remains tracking-only.

### Observed N6 delivery — 2026-11-19

The verified N6 implementation was normally pushed to `origin/work` as `320cfe5662bce2580d0ef3cf4de8a642e30b6f0f`. At `2026-11-19T14:50:28.2537480Z`, local HEAD, upstream and the live remote all matched and the working tree was clean. This follow-up is documentation-only. No live monitoring, external delivery, merge or deployment was performed.

## N7 governed memory and artifact lifecycle — 2026-11-19

One existing native ledger owner governs pending proposals, approved versions, scoped recall and deletion. N5 artifact publication, download, N6 completion or acknowledgment and the retained delivery history grant no authority to publish a memory. A native owner reviews exact text and provenance and approves that one operation. Artifact withdrawal revokes the original download and clears dependent N7 content, with operational bytes and receipts retained under their current class. The bounded inspection cut preserves lineage and original effect uncertainty and refuses prior holders, changed data and executable restore.

Windows qualification passed 404 backend regressions, 113 N4 effects cases, 138 responsibilities frontend cases and both browser workflows. Desktop Chromium and Pixel 7 emulation exercised real workers, scoped publications, stop-confirmed owner replacement and lost-response recovery. [Design and requirement mapping](../implementation/slice_07_design.md) · [Qualification, review closure and remaining gates](../implementation/slice_07_results.md)
