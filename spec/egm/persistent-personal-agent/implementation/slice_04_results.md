# Slice 4 results — IN_PROGRESS

Started2026-11-16; continued2026-11-17. **Implementation complete; approved fake/native Windows path verified. Broader qualification has documented blockers. Source and verification records have been pushed normally to `origin/work`; the observed delivery receipt is recorded below.** No production-readiness claim follows from this result.

The owner selected all three recommended policies: guarded approve-and-run, exact native human approval for every supported fake mutation, and eight protected recovery units inside the existing payer 48-unit ceiling. [Owner decisions](slice_04_owner_decisions_2026-11-16.md), [design and implementation clarifications](slice_04_effects_design_2026-11-16.md), [plan](slice_04_effects_plan_2026-11-16.md) and [inventory](slice_04_file_inventory.json) remain separate from verification evidence. The design review's revision-2 approval is not an implementation approval.

## Source and implemented scope

The work remains on `work`, from runtime baseline `a4b251ec219007761625c95c3637a6c02c01b559` and reviewed design-doc commit `7bd35d0afb5ee7774dc1bf26ce16244b631b55d6`. Integrated backend/worker/API/UI/contracts commit: `7efcc03080cad3e6790d4808cce1a8e92d7368db`. Windows evidence/harness/manual diagnostic commit: `4b1c6f1315db29d4d3f7dba9f560dce99b5f97b4`. The actual gates ran on the recorded source candidate before these commits; unchanged per-file hashes bind it to the committed implementation, with Git text-EOL normalization recorded separately. No pre-commit gate is falsely labelled as invoked after the commits. The final records follow-up changes documentation only.

Static source reconciliation found 23 responsibility service modules, fresh-only level-4 DDL pin `e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17`, and unchanged level 1–3 DDL pins/traffic. Six effects locale bundles contain 148 matching keys; each accounting bundle has 20 additions. No runtime dependencies were added. Actual implementation uses `EffectReview.tsx`, `combinedAccountingModel.ts`, shared strict validation and scoped opaque-ID recovery modules. The inventory records implementation amendments; some UI prototype paths and test-fixture ownership omissions were reconciled after their first edits within the selected scope. This chronology deviation is explicit and remains subject to final source/inventory review.

Implemented source covers one canonical owner/connection/G; typed fake message/document occurrences; explicit named preparation permission; separate fenced preparer and immutable adoption; original-session RAM witnesses; exact native human decisions and one-time admission; bounded readiness/runners/result ingress; an authenticated, jointly bound fake receiver journal; independent outcome/usage/stop evidence; exact original-only recovery; shared N3/N4 partitions; immutable incidents/quarantine; bounded raw-report representation and a recomputing verifier; scoped HTTP/generated DTOs; lazy selected-parent current and historical review UI.

The detailed [service](../../../backend/services/responsibility.md), [HTTP](../../../backend/api-responsibilities.md), [workers](../../../backend/core-workers.md), [web](../../../web/features-responsibilities.md) and [operator guide](../../../../docs-for-user/responsibility-lifecycle-evaluation.md) state the current semantics. These include final authority checks at actual accepted write entry, truthful one-call/zero-effect refusal after invocation, nonrefundable admitted-check synthetic lookup cost, exact three-frame query bytes, parent-only recovery remainder, parent-local public audit/revisions and read-only historical selectors. They make no claim that fake costs qualify a real provider or production spend control.

## Recorded intermediate evidence

Each row has its own source/time scope. Counts must not be summed or relabelled a final frozen-tree suite. Python checks used the qualified CPython 3.13.15/SQLite 3.53.1 executable, fresh external runtime homes, no bytecode/pytest cache and no inherited Azure/provider secrets. Heavy workloads were serialized on the Windows host.

| Check | Exact recorded result | Scope/limit |
| --- | --- | --- |
| N3 prerequisite | 40 passed in 20.39 s | Before N4 implementation; historical prerequisite |
| Task 1 original focused storage increment | 359 passed in 11.62 s; later candidate-bound seam run 34 passed in 2.80 s | Before subsequent independent-review corrections and final schema changes |
| Task 3 transport/worker compatibility | 179 passed in 92.90 s | All 30 new worker cases, old wire/listener, selected old planner pure/client/loop and architecture; unchanged POSIX/stripped-env old planner guard/process cases not selected |
| Early root core | 48 passed in 14.19 s; another root gate 59 passed in 33.17 s | Earlier implementation snapshots; not final review evidence |
| Corrected review core | 95 passed in 44.73 s | Private `review-core-1.log`; later history/range corrections are separate |
| Later corrected core | 104 passed / 1 failed | New level-4 old-planning range fixture/closure-verifier path; retain this failed broader run |
| Narrow range rerun | 1 passed | Followed fixture/verifier correction; not a rerun of the entire previous gate |
| Narrow queued-read/history rerun | 2 passed | Current ordering/history regressions; final broad API/contracts gate still pending |
| Earlier scoped frontend | 4 suites / 32 tests passed in 21.24 s | Model/rendered/history/current-return/evidence wording/accounting; no real browser or full build |
| Scoped TS/ESLint/i18n | Exit 0; scoped TS 7.39 s | Effects148 keys/six locales; used coverage 4,242/4,242 en/zh/de/uk/pl and 4,182/4,242 fr with existing fallback; unrelated literal report remains |
| Windows lost preparation reply smokes | 2 passed / 15 deselected in 21.42 s | Lost claim/proposal originals, one action, empty receiver; kernel-job descendants zero |
| First full Windows native phase | **10 passed / 7 failed in 519.28 s** | Private fixture `_append` wrapper lost the receiver's new byte-count return; do not hide or relabel this RED |
| Corrected native exact-success smoke | 1 passed / 16 deselected in 33.64 s | Wrapper forwards return and acceptance-hook kwargs; actual one invocation/one effect, no out-of-scope outbound action, zero descendants after cleanup |
| Task 1/3 architecture/import snapshots | Architecture OK; five import contracts kept / zero broken | Earlier bounded increments; final source boundary/import gate remains required |
| Final corrected core diagnostic | 111 passed in 22.19 s | `review-core-final-diagnostic.log`; logging/rethrow-only SQLite observer reported no SQLite error. Earlier freeze run remains 102 passed / 1 failed / 3 setup errors, not erased |
| Exact preparation lease closure | 5 passed in 2.00 s | Immediate adoption/release/definite-denial/result/expiry lease removal, before a later human write |
| Voice/config compatibility | 185 passed in 72.54 s | Narrow lazy facade correction; concrete speech selection and existing config/API behavior preserved |
| Listener/worker/wire compatibility | 65 passed in 53.42 s | Deterministic pre-bound single-socket platform-probe regression; no OS/version emulation or observer filter |
| Native after-acceptance crash/restart/lookup | 1 passed in 23.24 s | Both generations outbound/process zero after the two actual Windows process causes were corrected |
| Latest scoped frontend | 47 passed in 23.65 s; scoped TS/ESLint/i18n exit 0 | Later six-test accounting wording check also passed; complete frontend gate remains separate |
| Independent literal probes | 4 passed in 1.08 s | Source-bound adversarial probes; separate from controller broad/native/browser gates |

The native fixture bug caused a failure after durable invocation and before accepted mutation, rather than successful fake delivery. The fixture now propagates the receiver return and final-permit kwargs; assertions were preserved. The one corrected success smoke proves its own case only. Stronger Linux hostile-worker isolation, Windows ACL qualification, power loss and backup/restore are not inferred from these process checks.

## Independent review and remaining gates

The [fresh independent implementation source review](slice_04_implementation_review_2026-11-16.md) now records **0 Critical / 0 Important / 0 Minor findings open** on its exact85-file snapshot, source-set SHA-256 `c13c8c5a4364c0bba835c7d39e2386928c861e6d18f81905f7efbeb1be258ebf`. R1–R25 and smaller corrections were reread; the four adversarial probes passed. R25 constrained malformed diagnostic identity fields rather than logging arbitrary header/path text; no real credential exposure was observed. Later rereads checked bounded current-view GET-only UI recovery, explicit supported evaluation context, same-URL native inspection GET retries, closed telemetry and the manual script's nonsecret stage/validated-draft reporting. Remaining full frontend/compatibility, diagnostic and delivery gates stay separate. Any further executable/test change needs a targeted review/hash refresh.

All six earlier whole-browser attempts remain RED. In the first four, Pixel7 passed each, while desktop encountered respectively a positively correlated no-apply transaction deadline, an unknown effect-command result, an unknown parent admission, and an applied intent whose one-pass preparer did not produce a displayed action. The latter's actual worker disposition was not retained. Quiet and actual UI-rate/SSE personal-workspace probes adopted once but did not explain that failure. A kernel image probe found only exited `conhost.exe` after a successful preparer, disproving an inference from job count alone. Later forensic captures and the final seventh pass are recorded separately below. Unknown mutation delivery uses exact original-command GET-only inspection; only strict correlated native no-apply proof permits one deliberate user retry. No unknown command is resent.

| Required closeout | Current status |
| --- | --- |
| Full responsibility + architecture tests | 832 passed / 23 skipped / 9 failed in488.57 s; no source change during the run. All130 N4-file cases passed, including17 native process cases; all9 failure selectors reproduce on baseline `a4b251ec2` in25.05 s |
| Full API | 1,133 passed / 23 skipped / 11 failed in217.42 s; all11 failure selectors reproduce on `a4b251ec2` in22.69 s. Only the unrelated browser-audit file changed during this run; backend/API inputs stayed unchanged |
| Standalone architecture/import checks | PASS; architecture boundaries OK; five import contracts kept / zero broken |
| Final contracts export/generation/equality and turn-v2 preservation gate | PASS,39.18 s; both turn-v2 hashes unchanged |
| Public `effects` phase | 113 passed in34.51 s, no skips/failures, frozen current source |
| Standalone final Windows native phase | PASS:17 passed,253.82s, no skips/failures; kernel-job cleanup verified. Only the unrelated audit file changed during this run; native inputs stayed unchanged. First standalone10-pass/7-failure result remains RED |
| Native desktop and Pixel7 browser acceptance | PASS: actual2/2,207.672s, no unexpected/skipped/flaky cases; source1,076 inputs unchanged and all owned jobs cleaned. Six earlier RED captures retained |
| Exact full frontend `npm run check` | Both attempts remain RED: two workers1,315 passed/3 failed; one worker1,317 passed/1 failed in884.62s. The latter is an unresolved5s settings-draft timeout; not classified as baseline or passed. All44 new N4 cases passed;22 affected-file tests passed unchanged in isolation |
| Separate lint/localization/build/budgets | PASS: lint0 errors/51 warnings; i18n parity/audit; production build202.411s; all unchanged route budgets3.930s. These do not convert either full-command failure into a pass |
| Fresh independent source hashes/probes and zero-load-bearing-findings verdict | Source snapshot cleared; broader delivery gates pending |
| Manual offline/live Azure diagnostic | Offline PASS13.062s through real native approval and one fake effect. Exactly one live SDK request returned HTTP400/BadRequest at model_request; no draft/token usage returned, no native model-draft flow or retry. See diagnostic details below |
| Logical implementation commits | `7efcc03080cad3e6790d4808cce1a8e92d7368db` and `4b1c6f1315db29d4d3f7dba9f560dce99b5f97b4`; source hashes match the reviewed candidate |
| Remote/records delivery | Normal push through `be42e5d8c21e68281a2f426df8d6c82f30336833`; remote ref, local HEAD and upstream agreed and the working tree was clean at2026-11-17T03:45:36Z. A documentation-only receipt follow-up preserves the same executable source |

The Linux-only `handoff-process`, `accounting-process`, `handoff-browser` and `accounting-browser` invocations each report **exit2 / NOT RUN on Windows** in their current records. Their meanings are unchanged; neither the portable N4 native phase nor the owner's deferral turns them into passes.

| Existing compatibility phase | Actual current result |
| --- | --- |
| `handoff` | Exit1 in model group:107 passed/1 skipped/6 failed,42.27s; later aggregate groups not reached |
| `handoff-storage` | Exit1:116 passed/2 failed,16.37s; the same baseline-reproduced Windows symlink privilege cases |
| `handoff-http` | Exit0:30 passed,60.33s; canonical route-surface group2 passed,7.30s |
| `accounting` | Exit1:43 passed/1 failed,40.65s; baseline-reproduced POSIX-mode assertion |
| Original lifecycle `browser` | Exit1:0 passed/2 unexpected,176.745s, no skips/flaky; both timed out at disabled/detached Check saved result. Paused state was visible; exact recovery-button race/cause remains unqualified |
| `companion-browser` | Exit1 before browser launch: evaluation-instance HTTP probe failed; backend job required forced cleanup,3 live processes to0. No GUI test case executed; startup cause unproved, previous companion qualification remains open |

An earlier original-browser invocation was interrupted with an empty final result and no matching harness/backend/owned-child process remaining when inspected. Its partial log and private runtime home are retained as unqualified forensic evidence, not a pass or consistent backup. The later original-browser result above came from a fresh home; it does not erase that interruption. All N4 final native/browser jobs had confirmed cleanup independently; the companion forced cleanup is explicitly separate.

Previously reproduced Windows POSIX/symlink/stripped-environment failures and Linux-only skips remain baseline evidence until the controller records exact final-run comparison. Neither unchanged baseline failures nor the earlier companion browser failure may be silently converted into N4 passes. Hardware/phone/other-channel parity and production availability are unqualified.

The first final full frontend attempt ran for 1,132.099 s and remains an exit-1 result (`final-frontend.log`, SHA-256 `2a2dd27f5bfb0b788f771828362260e7b896911505a1d5ccea5c3e5cf82fb0ee`). It failed in existing `learner-card-math`, `session-viewer-panel`, and `settings-unified-draft` waits; these tests and their production paths are unchanged from the N3 base. Their focused rerun passed all22 in16.68 s with unchanged assertions/timeouts and two workers (`final-frontend-focused.log`, SHA-256 `272259eb536d4ffe50a83d9e0d21a58ebe6ca74e06c5c98cbe7f6ee921ce35b3`). The isolated result does not establish a full pass or prove the initial cause. Only `evaluation_app.py` metadata sanitization changed during the full run; all frontend inputs stayed byte-identical. The source guard correctly reports this fixture delta, rather than an all-repository freeze.

The complete one-worker rerun remains exit1:1,317 passed/1 failed across182 files,884.62s of Vitest and1,016.799s overall. The unchanged settings-draft test “removes pending state when an edit is reverted” exceeded5s. Independent static inspection found no concrete N4 cross-suite leak or baseline fixture cause: the new suites clean up, restore timers/globals and use isolated runners; the relevant settings sources/configuration are unchanged. This does not prove an environmental cause or classify the failure as baseline. No assertion, timeout or skip was changed. Raw `final-frontend-retry.log` SHA-256: `2492883ab1fd62fb582c4c903c7ffa04e1a7522ff91b2e3617d404869ad165d6`.

The owner's definition of done permits required checks to “pass or have honestly documented blockers.” The approved fake path is implemented and verified; this full frontend qualification blocker stays open. Separately invoked lint, localization, build and budgets pass on the same frozen source. `/co-writer` remains317/320KB; root shell295/390KB; all other budgets are unchanged and pass. Separate stages are evidence for their own assertions, not a successful full pipeline.

The fifth full browser capture (`effects-browser-forensic.log`, retained `aven-browser-evidence-00y48ee4`) lasted366.813 s: Pixel7 passed, desktop failed, no skips/flaky cases. Desktop's message recovery completed. Its document had already been immutably adopted with expected version99, the full displayed content check passed, and the canonical preparation was closed/adopted/report1. One existing same-worker client retry recovered a typed temporary worker refusal; no extra worker or occurrence was created. The final DOM instead contained the generic availability failure and Retry loading control. The exact triggering read was not captured, so its cause is unproved. All three backend generations reported outbound/process0/0, all owned trees ended at zero, the checked home was removed and1,076 frontend inputs stayed unchanged. A bounded harness-only repair may use the existing read-only UI, retaining exact native identity/action and both POST counts; it must not mask a wrong ready-state value or repost a command.

Capture6 (`effects-browser-read-repair.log`, `aven-browser-evidence-h_hovklf`) remains0 passed/2 failed,224.625s: desktop's owned-parent verification GET returned native503 `operation_unfinished/unknown`; mobile's effect-detail GET returned native503 `queue_expired/not_applied`. These were read failures, not effect/mutation mismatches. The final helper retries at most four GETs of the identical URL/query with0/1/2/4 backoff, only for strict native1.0/503/closed transient errors. Authorization, unsupported mode, protocol mismatch and other responses fail. Positive exact identities, receipts, values and all mutation counts stay asserted; no timeout or product behavior changed.

Capture7 (`effects-browser-seventh.log`, `aven-browser-evidence-irdm1jsy`) passed both projects. Six actual separately run preparers each closed one adopted preparation with final report1. Four original receiver operations each have one invocation: Alice and Carol each have one committed message and one document precondition refusal with zero effects. All three backend generations have outbound/process0/0 and correct lifecycle closure; all owned descendants ended at zero, the checked runtime home was removed, and1,076 frontend inputs stayed unchanged. No UI availability repair or mutation retry was used; one mobile verification GET received `queue_full/not_applied` and the same-URL retry succeeded after1s. Four representative screenshots were inspected; exact inert content/context/history were readable and document/effects/review horizontal overflow was absent. This is Chromium device emulation and contextual UI verification, not real-device or comprehensive WCAG qualification. Private `windows-evidence-summary.json` SHA-256: `a79aa744a9b3e64e9f929cb7d2eba6812ed41c175c5ca50f5ac9b85795067c1a`.

## Focused diagnostic

The offline rehearsal ran after the implementation gates and passed through real native authentication/API, a separate guarded preparer, exact one-time approval, canonical owner/SQLite and the fake receiver. It recorded one invocation/one committed fake effect and successful original-approval recovery. It read no credentials and made no model request. `final-azure-offline.log` SHA-256: `540c85d12a7b787d10e082f6048e535147efda9d429250196b2aee55f1d0ea03`.

The authorized local Azure configuration was then used for **exactly one SDK request**, with `max_retries=0`, `max_output_tokens=512`, `store=false` and no credential export to child processes. The21.704s diagnostic returned **HTTP400 / BadRequestError at model_request**. No validated draft or usage was returned and no model-draft native flow was attempted. The error body was not retained; its precise cause is unqualified. No second keyed request was made. `final-azure-live.log` SHA-256: `7be15e1a5d58568ffc036ee3f9e8090932b99aed32bb0f5c55cc940e879e374d`.

This manual diagnostic is separate from the product path and from synthetic fixture accounting. It proves neither Azure model compatibility nor a production spend/effect boundary. Credentials were not recorded, staged or committed. No live product adapter, standing approval, real account mutation, N5 or N6–N9 capability was introduced.

## Individually reported acceptance

These results cover the implemented fake/native Windows slice. They do not qualify real providers, hostile-worker OS isolation, hardware loss or the deferred Linux cases. The verification manifest retains exact test selectors; the [plan catalogue](slice_04_effects_plan_2026-11-16.md) remains the requirement definition. `COMP01` retains the broader qualification blocker despite passing individual interface/hash/budget assertions.

| ID | Result | Actual oracle/evidence |
| --- | --- | --- |
| N4-ID01 | Pass | Canonical exact UTF-8/digest changes and unsafe/unsupported input refusal; domain cases in113-pass phase |
| N4-PREP01 | Pass | One current immutable adoption; stale/expired/replaced holders denied; ledger/worker plus actual lease-expiry process case |
| N4-PREP02 | Pass | Lost claim/proposal originals reuse one occurrence; human wait outlives closed prep lease; native17 |
| N4-APR01 | Pass | Native actor/account/workspace/session/context/action binding; HTTP/owner and both real browser projects |
| N4-APR02 | Pass | Concurrent/replayed decisions consume once; actual browser receiver originals each have one invocation |
| N4-APR03 | Pass | Expiry, profile/permission/control/payload changes invalidate current authority; final expiry after invocation cannot mutate |
| N4-SEND01 | Pass | Final guarded acceptance after COMMIT, no SQL/provider wait on owner; owner/receiver and native delayed-completion cases |
| N4-SEND02 | Pass | Earlier accepted control yields zero calls/effects; handoff-first late completion remains truthful; native process races |
| N4-FAKE01 | Pass | Atomic journal mutation/evidence, document CAS, independent invocation/effect counts and provider idempotency; receiver6 |
| N4-FAKE02 | Pass | Success/refusal, pre/post-acceptance uncertainty, lost/duplicate/conflicting facts; receiver/owner/ledger/native cases |
| N4-REC01 | Pass | Original-only success/unknown/no-result/unavailable recovery, bounded checks and no resend; native17 plus desktop/mobile |
| N4-REC02 | Pass | Forged/tampered/unbound/late identity rejected or conservatively classified; domain/ledger/HTTP cases |
| N4-CRASH01 | Pass | Real owner admission/acceptance/invocation/lookup restart cuts preserve original obligation; native17, no hardware-loss inference |
| N4-BUD01 | Pass | Combined planning/effect/recovery all-or-none accounting on original parent/payer pins; ledger and independent literal probes |
| N4-BUD02 | Pass | Eight-within48 protected partition, exhaustion, original lookup cost and no attempt/slot or revision refill; ledger/owner |
| N4-BUD03 | Pass | Lost qualification restores actual liability even over caps, keeps high-water truth and quarantines forward work; ledger/verifier/probes |
| N4-SEC01 | Pass | Direct worker/provider/approval bypass denied; isolated preparer, fixed fake catalogue, native observer/network-guard zero; worker/HTTP/native/browser |
| N4-UI01 | Pass | Exact current/history inspection, native decisions and original lookup; rendered cases plus desktop/Pixel7 actual2/2 and screenshot/overflow inspection |
| N4-COMP01 | Blocked broader qualification | Interface/hash/native command/SSE and individual build/budget checks pass; exact full npm check retains an unresolved settings-test timeout. Old harness statuses remain separately recorded |

## Durable source/evidence identity and deviations

The [verification manifest](slice_04_verification_manifest_2026-11-16.json) records85 reviewed source/test/generated paths, their raw Windows SHA-256 and committed Git-blob SHA-256,26 exact gate commands/statuses/log hashes, baseline comparisons, native/browser artifact references, the19 acceptance mappings and the single SDK attempt. Text-EOL-only differences are identified rather than silently equating raw Windows bytes with a normalized checkout. Raw logs, runtime databases, cookies, journals, profiles and credential bindings remain private and excluded from Git. The five earlier evidence archives are unchanged.

Justified implementation clarifications are recorded in design§17: exact acceptance-time authority checks, nonrefundable bounded lookup admission cost and exact three-frame bytes, safe qualified integer horizon/physical page cap, private-account preparation recovery, parent-local public revisions and read-only history. Owner policies S4-D1–D3 did not change. UI prototype path consolidation and test ownership omissions were reconciled after initial edits; the inventory does not falsely claim universal pre-edit amendment timing. Final review covered the actual amended source.

The two observed Windows metadata subprocess paths were removed at their causes: defer concrete voice adapters until selection and start the private listener's single bound socket directly with the same server protocol/lifespan. No process-event filter, platform emulation, hidden warmup, retry/allowance refill, arbitrary provider or budget relaxation was introduced. Harness-only typed original-result/read recovery now respects actual transient/unknown semantics while preserving IDs, positive assertions, mutation counts and timeouts.

## Remaining qualification and next entry point

No N4 owner policy question remains open. Broader qualification is not complete: exact full frontend timeout, legacy lifecycle/companion browser checks, Linux hostile-worker/kill cases, Windows ACL isolation, hardware/power-loss, operations/upgrade/restore, real cost classes and provider boundaries remain explicit. The Azure400 does not qualify model/provider compatibility. Whole AVEN A–G scenarios, real autonomous outcome execution, other surfaces/devices and production readiness are not passed.

The next programme slice is N5 design, not an activated implementation. It must establish its own actual model/provider, spend/egress, evidence/challenge and authority boundaries, preserve these original-operation controls and revisit inherited qualification on an adequate environment. The [handoff](SESSION_HANDOFF_2026-11-16.md) and [programme ledger](../programme/PROGRAMME_LEDGER.md) carry the exact continuation. No N5–N9 coding, main merge or deployment occurred in this work.

## Observed delivery receipt

After fetching and verifying the unchanged `origin/work` target, a normal push delivered design, implementation, harness and verification records through `be42e5d8c21e68281a2f426df8d6c82f30336833`. `git ls-remote origin refs/heads/work`, local HEAD and origin/work all returned that commit; `git status --short --branch` showed no tracked or untracked changes at2026-11-17T03:45:36Z. This receipt is committed in a documentation-only follow-up; it does not rerun or relabel the earlier source-candidate gates. The final receipt tip is verified by the controller after its normal push. No force push, merge to main or deployment occurred.
