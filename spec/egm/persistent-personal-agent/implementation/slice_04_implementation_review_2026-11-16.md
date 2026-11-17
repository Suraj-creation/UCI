# N4 independent implementation review

Review began 2026-11-16 and continued on 2026-11-17. Reviewer: the fresh independent implementation-review seat; this reviewer did not design or implement the production source.

**Recorded N4 source verdict: approved, with 0 Critical / 0 Important / 0 Minor findings open on the 85-file snapshot below. Native and both browser projects passed; broader frontend qualification has an unresolved full-check timeout, and broader failed runs retain their actual status.** This approves the verified N4 source scope with the documented qualification blocker; it is not a blanket all-gates-ready or whole-application qualification claim. A later executable/test change requires another targeted review and updated source identity before delivery.

## Scope and reviewed authority

The reviewer read AGENTS.md, AGENT.md, CODEX.md, the selected S4-D1–D3 owner decisions, design revision 2 including its implementation clarifications, plan/inventory, design-review record, owning contracts, and requesting/receiving-review and verification skills. Systematic debugging was used for the observed process/import failures.

The selected policies remain guarded approve-and-run, exact native HTTP approval for every supported fake mutation, a five-minute review/approval upper bound, one canonical owner/ledger/guard, and separate approval/admission/effect/usage certainty. The parent remains tracking-only with execution unavailable. The only mutations are typed fake `message.send` and `document.update`; no model/worker/chat/voice approval authority or N5–N9 execution was added.

Combined admission keeps the original parent 40-unit ceiling with eight protected, and the payer 48-unit ceiling with eight protected (40 forward). Preparation, effects, old planning and original-operation recovery share those pins. The review specifically challenged original identity/no resend, current preparation ownership, original-session RAM witnesses, actual acceptance checks, finite result/readiness capacity, resource restoration/quarantine, private-journal identity and scoped UI recovery/history.

Production and tracked implementation review was read-only. Only ignored private probes/evidence were written, followed by this explicitly assigned public record. No commit, push, real credential/.env inspection, provider/SDK/model/Azure request or subagent dispatch was made by this reviewer. Probe keys were freshly generated synthetic fixture keys. The controller owns implementation, broader gates, commits/push and any separately authorized single diagnostic.

## Source identity

- Source baseline: `a4b251ec219007761625c95c3637a6c02c01b559`.
- HEAD at the reviewed implementation snapshot: `7bd35d0afb5ee7774dc1bf26ce16244b631b55d6`, plus the intended working-tree implementation. HEAD alone does not identify the reviewed code.
- Reviewed source/test/tooling/generated entries: **85**.
- Deterministic source-set SHA-256: `c13c8c5a4364c0bba835c7d39e2386928c861e6d18f81905f7efbeb1be258ebf`.
- Private exact manifest: `.superpowers/sdd/slice_04_effects/final-review/fresh-independent-inspection-read-source-manifest.json`, SHA-256 `de35b7a0734c9ce734ff09a90455444b1ebddc047a161efc1041501d49d29887`.
- Level-4 DDL pin: `e0756535611548381eb1789dcead588a0eaceef59dab57d5a1ff879163eb4f17`. The old level-1/2/3 DDL prefix/pins and old traffic remain separate compatibility obligations; they were not widened to implement level 4.

The source-set digest is SHA-256 over UTF-8 lines in the manifest's recorded path order (reproduced in the table below), each line `path + space + raw-file-SHA256`, LF-joined without a trailing LF. This records the actual Windows path-sorted enumeration rather than assuming a different platform's collation. The exact Windows working-tree byte hashes are listed at the end; documentation-only reconciliation does not change that executable/test snapshot.

## Findings and actual closures

R labels below identify implementation-review findings, not the earlier design review's I1–I4. All code findings listed here were corrected and reread; evidence scope and remaining qualification are stated separately.

| IDs | Finding and closure |
| --- | --- |
| R1, R16 | Invalidated approvals retained raw original proofs in RAM and could leak the per-UID witness slots; wall-clock rollback before approval could extend the monotonic witness beyond 300 seconds. Canonical live-approval purging now drops invalidated witnesses, active capacity remains 32/4, original capacity refusals stay refusals, and witness duration is capped by the pinned TTL. Recycling/capacity/replay/rollback regressions are present. |
| R2 | Recovery-only withdrawal advanced forward permission version and disabled otherwise unchanged forward review. Its version transition is now independent; forward revocation still invalidates. A stopped-recovery action can still receive one deliberate exact forward approval. |
| R3, R17 | Priority controls created uncoalesced ordinary wake markers, and forward discovery could precede already queued ordinary work. Wakeup is coalesced, accepted controls retain priority, one reserved result is served per normal pass, ordinary queued work precedes a forward tick, and forward polling remains at 500 ms. |
| R4, R5; C1–C3 | Local no-handoff evidence was labelled as receiver confirmation; valid catalogues above 100 were hidden; cached receiver unavailability/time-current read-only state were misprojected; Unicode opaque contexts could cause an internal error. Neutral six-locale copy, catalogue bound 200, cached availability/current read-only projection and strict URL-safe context grammar close these cases. |
| R6, R10, R11; C4 | Combined slots omitted old planning; query bytes counted one fact copy; effective recovery remaining disclosed foreign payer use; partial shared contention reused an absolute at-limit label. Planning slots are now included/attributed; exact request/result/canonical-copy query bytes are verified; recovery remainder is parent-only with generic contention; the 1.1 view alone uses an existing neutral six-locale label. Legacy 1.0 copy is unchanged. |
| R7 | Original claim replay/result could disclose work input after native denial or permission/profile expiry. Materialization now checks current native and forward authority, definite denial fences/closes the attempt, unavailable native source discloses no input without pretending a terminal grant, and restoring access cannot revive the old holder/fence. |
| R8 | The native fixture's append wrapper dropped the receiver's new byte-count return, causing failure after invocation. Return and acceptance-check arguments are forwarded; intermediate RED runs are retained. |
| R9, R15 | Authenticated impossible facts or altered receipt IDs could gain settlement authority. Malformed/forged/unbound facts now change no canonical state; otherwise valid altered IDs are bounded conflict evidence and cannot qualify a fresh release. Usage, stop, invocation count and effect count remain separate. |
| R12, R19 | Final validation preceded invocation fsync and used a cached base profile. A final native/time permit now runs after framing and directly before accepted mutation write entry, re-reading qualified profile/bindings. Refusal after an invocation records truthful nonmutating failure, not a zero-call claim. Pre-admission ready checks and finite lookup acceptance have the same fresh qualified boundary. |
| R13 | Receiver key could equal a registered worker key. The binding rejects reuse generically; no raw key value is exposed. |
| R14 | Signed extreme amounts could overflow/round combined aggregates. The hard level-4 logical page cap and derived qualified-counter bound prevent promotion of outside-domain values. Raw claims stay immutable unqualified evidence; attributed incidents restore conservative liability and quarantine. Retained verification recomputes classification, promoted coordinates and counter high-water. Moderate qualified overruns retain full truth; old planning outliers retain original unknown use. |
| R18 | A synchronous post-COMMIT lookup failure before a runner started could stay pending until restart. Unowned committed queries are now closed unknown in catch/finally, with no refund or resend. |
| R20 | Old actions/reviews were retained only in private SQL. Same scoped paths now retrieve complete old payload/permission/decision by bounded action/review selection. Metadata is latest-100, known historical UUIDs remain retrievable, foreign/mismatched IDs refuse, historical context is absent, commands are hidden/blocked, and effects are attributed only to the consuming review. |
| R21 | A last audit change overwrote the preparation tuple with a parent tuple and returned the wrong lease-close key. Separate `parent_key` preserves preparation identity; five owner regressions assert immediate exact lease removal before later human cleanup. |
| R22 | Blanket 5xx handling trapped metadata after a correlated positive native no-apply refusal. The effects-only parser now requires strict protocol, current qualified owner, a narrow preapplication whitelist and exact command ID; intrinsic-unknown codes remain unknown. The sole no-ID exception is native pre-dispatch 422 invalid_request. Fresh reads and an explicit user click are required; no automatic POST or absence-based retry was introduced. |
| R23 | Pure voice config imports eagerly loaded concrete adapters/aiohttp, whose Windows platform probe could spawn a process. Same-signature facade getters now defer only registry selection and preserve singleton/error/cap/API behavior. Fresh-process import blocking proves the actual old chain RED and corrected path GREEN; no SDK facade refactor or OS emulation was made. |
| R24 | Uvicorn probed platform before checking multiworker use even for one prebound private socket. The private single-worker/no-reload startup uses the same loaded h11 protocol/state/lifespan and asyncio socket server, with unchanged exact loopback bind and shutdown. It omits only the irrelevant platform/socket-sharing branch. No library patch, cache warmup, fallback port or audit exemption was used. |
| R25 | Diagnostic output names were whitelisted, but malformed raw header/path values could contain arbitrary content. Important potential privacy/logging defect; no observed real secret exposure. Registered worker/UUID/sequence/integer/status/operation/outcome/code grammars now bound retained values, invalid values become null, and observation/error/count semantics remain. No draft/auth/cookie/key/signature/body text is logged. |
| C5 | The browser read-repair qualifier initially omitted explicit mode/support/write-access checks. It now also requires evaluation mode, enabled and tracking-supported true, and read-only false. This closes the minor test-qualification gap without changing a selector, retry, authority or deadline. |

## Independent verification and inspected evidence

The reviewer's final four adversarial probes ran with the qualified Python executable, required qualified storage, an OS-only child environment and a fresh external home. The process exited before its checked temporary home was removed. **4 passed in 1.08 seconds**, on the preserved core snapshot before the later import/listener/UI/harness changes. They are not falsely reported as a rerun on those later changes.

The probes independently asserted malformed signed input after valid settlement is a complete no-op; two idempotent invocations can retain one original use/effect; harmless-dimension altered receipt IDs quarantine the binding without inventing usage/stop conflict; and raw MAX byte use restores exactly 278428 bytes/15 fixture residuals while preserving qualified stop and integer aggregates. Probe source SHA-256 `475e38c83f2a8cab59b74967264f355622b60b1e9536577a713eb6367bacdd20`; final probe log SHA-256 `fa33f600e39529e6d6f6c5502a8da4bed979670612e36969bb66d71bec467221`.

Controller/specialist evidence was read with its actual scope, rather than inferred from a success message:

- Corrected core log: 111 passed in 22.19 s. The inspected diagnostic plugin logs unexpected SQLite errors and rethrows; it changes no assertions, values or deadlines.
- Exact preparation-lease closure gate: 5 passed / 19 deselected in 2.00 s.
- Voice config import: old deterministic RED, corrected 1 passed in 1.47 s; voice/config/API regression log: 185 passed in 72.54 s.
- Private listener/worker/old-wire compatibility: 65 passed in 53.42 s. Permanent-audit native accepted/restart/original-lookup case: 1 passed in 23.24 s with reported outbound/process 0/0 and checked owned cleanup.
- Full standalone N4 native-process gate: 17 passed in 253.82 s. The source guard reports an audit-only change during execution; only `web/tests/e2e/responsibility-effects.audit.ts` changed, while Python runtime/process-test inputs stayed fixed. This is not represented as an entirely unchanged 85-file run.
- UI specialist's final guard gate: 47 tests plus scoped TypeScript/ESLint/i18n passed. It includes five first-RED strictness cases and the oversized UTF-8 pre-body 422 case. The source and assertions were independently inspected.
- Combined-copy gate: 2 suites / 6 tests passed in 26.21 s; neutral 1.1 mapping and legacy copy preservation were inspected.

The subsequent broader results were inspected with their actual status:

- Responsibility/architecture: 832 passed, 23 skipped, 9 failed in 488.57 s; the same nine selectors failed on the a4 baseline in 25.05 s. The controller reports all 130 cases in new N4 files passed without skips, including 17 native cases.
- API: 1133 passed, 23 skipped, 11 failed in 217.42 s; the same eleven selectors failed on the a4 baseline in 22.69 s. Baseline reproduction is recorded evidence, not a silent conversion to a green whole-suite result.
- Public effects phase: 113 passed in 34.51 s, including the new fresh import-boundary case. Architecture, imports (5 kept / 0 broken) and generated-contract checks report exit zero. Those gate source guards retain their contemporaneous audit hashes; they are not executions of the final strengthened browser helper.
- First exact full frontend check: 1315 passed / 3 failed across 182 files. The unchanged three files then passed all 22 focused cases. The full one-worker rerun recorded 1317 passed / 1 failed across 182 files in 884.62 s: unchanged settings test “removes pending state when an edit is reverted” timed out at 5,000 ms. All 44 cases in new N4 files passed. The focused result does not replace the failed full gate, and baseline attribution of this frontend timeout is unproved.

These results do not establish that all remaining gates passed. The reviewer ran no tests during the read-repair/report, inspection-GET or frontend-failure follow-ups. Remaining lint/i18n/build/performance outcomes must be recorded from their actual root-owned execution.

## Browser unknown delivery and failure record

All six whole-browser RED phases are preserved. Pixel 7 repeatedly completed earlier deep flows, while desktop encountered distinct failures: positive no-apply delivery initially trapped by UI; unknown effects delivery; unknown second parent admission; an exit-zero worker without a displayed action; and, in the fifth forensic run, an adopted document behind the whole-page generic availability error. The sixth phase recorded 0 expected / 2 unexpected in 224.625 s: desktop parent-detail and mobile effect-detail inspection GETs received native transient 503 responses. None was converted into a pass, and worker exit zero is not an adoption proof.

Effects delivery now uses bounded original-command GET-only inspection. Parent helpers consistently use lifecycle's established automatic lookup and `Check saved result`, also GET-only on the original UUID. POST count stays fixed; continuation requires positive native applied receipt with matching UUID/operation and, for parents, an owned scoped record/instance. Negative unknown reads may lack a command ID under the native error contract; a supplied wrong ID fails. Unknown/missing receipts after the bound fail the scenario, never authorize a new occurrence. Known no-apply retry remains a separate explicit one-click path after its positive proof.

The quiet and realistic UI-poll/SSE personal-workspace prep probes each adopted once. The fifth forensic run's retained canonical/worker evidence establishes the expected version-99 document was adopted, but no failed-run network trace identifies the causing GET/abort/protocol error. The conhost observation does not establish a lifecycle fix. No lifecycle/retry/release-policy change or semantic gate waiver is approved solely from these observations.

The final test-only current-view helper may click the existing Retry loading control only while the exact generic availability-unknown paragraph is visible. Four attempts on the existing 0/1/2/4-second schedule share a per-project budget. The original 35-second value deadline and expected values remain. Before continuation, native protocol/evaluation/support/access, original account/workspace/instance/store epoch and the same owned parent/intent/action/digest are checked; both POST counts must remain unchanged. The helper uses only reads and the actual View/Return to current controls. A ready wrong value receives no repair, and historical selection/full-content/digest/version/command-free assertions stay outside the helper. The installed Playwright implementation confirms generator assertion failures propagate and the poll retains its deadline. New GET telemetry is capped at 400 entries and retains only a closed kind/event/status/timestamp, never raw URL/query/headers/body/error text.

After the sixth RED, the generic verification read helper gained at most four same-URL/query/context GET attempts on the 0/1/2/4-second schedule, with redirects disabled. Only exact native 1.0 closed-shape 503 errors with known unavailable codes and unknown/not_applied read outcomes permit another GET; a supplied receipt command ID must match the original URL. Other status/authentication/denial/404, malformed or wrong-protocol responses fail. HTTP 200 must have the expected native protocol, and all caller exact context/action/value/CID/operation checks remain. This adds no POST, new command/occurrence, provider lookup or mutation-outcome conclusion. Timeout settings remain unchanged and exhaustion fails. Validated closed attempt/delay/code/outcome fields share the existing 400-record telemetry cap; raw URL/query/body/error text is not retained.

The actual seventh capture then passed both desktop and Pixel 7 projects: 2 expected / 0 unexpected / 0 skipped / 0 flaky in 207.672 s, against the final audit hash in this manifest. The inspected Windows evidence summary has SHA-256 `a79aa744a9b3e64e9f929cb7d2eba6812ed41c175c5ca50f5ac9b85795067c1a`. It records six real preparers and adopted rows, all three native generations at 0 outbound / 0 process actions, zero owned descendants, checked home deletion and 1,076 frontend/input hashes unchanged. Each project observed one message invocation/effect and one document invocation/zero effects; original lookup/no resend, history/read-only and foreign-account denial checks passed. UI read repairs, unknown/parent receipt inspections and positive-no-apply retries were zero in this passing capture. One mobile verification GET received queue_full/not_applied and then same-URL 200 on the next allowed read. Earlier REDs remain retained.

## Remaining whole-frontend blocker

The fresh static review found no concrete N4 cross-suite leak or concrete baseline fixture cause for the settings timeout. Both new rendered suites unmount, unstub globals and restore real timers after each case; Effects also clears its recovery principal, and asynchronous timer advances are awaited. Owned effects/accounting reads/timers are aborted/cleared on unmount. The installed Vitest 4 defaults to isolated forked files; runner reuse requires non-isolated tasks, while isolated modules/mocks are reset. The project does not disable isolation. Shared setup clears DOM/storage/mocks. Four intervening file summaries and six passing settings cases precede the timed-out case; log proximity to EffectsSection is not causal evidence.

The settings fixture/provider/staged hook/UI provider, Vitest config and shared setup are unchanged from a4. The test renders, awaits ready(), changes the local workspace value twice and asserts clean. The provider uses per-mount maps and immediate mocked settings replies; ready() uses RTL waitFor and its timer-zero drain. The timeout stack identifies the test declaration rather than the last body step. It does not prove where progress stopped, host resource pressure, a leaked clock, or a baseline defect. No unrelated settings fix, timeout increase, skip or qualification waiver is justified from this read. The failed full run remains a documented qualification blocker under the selected mandate, separate from the verified N4 source/native/browser scope.

## Diagnostic retention and chronology

Metadata telemetry is capped at 400 records per private listener instance. Retention uses a fixed path list after teardown callbacks and includes the synthetic canonical DB/sidecars, receiver journal and bounded observations; credential binding/native credential files are excluded. Canonical artifacts necessarily contain synthetic action state and signed provider facts, distinct from telemetry logging. Cleanup failures still raise/retain the checked home. Unconfirmed teardown makes raw artifacts forensic/unqualified, not a consistent backup or proof of absence.

Inventory chronology is explicit: some UI prototype/test-fixture paths and the existing listener regression path were reconciled after their first edits; J119 corrects that omission. This record does not claim every amendment preceded every edit. The actual reviewed path/hash list below is authoritative for this snapshot; root owns broader inventory/results reconciliation.

The optional smoke tool now adds fixed stage labels and places its already validated synthetic draft in the report before the local fake flow. A caught local-flow failure can emit the one model output without repeating the SDK request. This is report preservation, not a durable completion checkpoint. Typed/fixed-target validation, one create call, max_retries=0, client/configuration semantics and exception redaction are unchanged. The reviewer performed no offline execution, Azure SDK call or credential read in this follow-up; the controller reports no live diagnostic yet.

## Qualification limits and remaining work

The native and desktop/Pixel-7 outcomes above qualify their selected Windows fake-effect scope. Whole-frontend qualification remains blocked by the unresolved full-check settings timeout; remaining root-owned lint/i18n/build/performance results must still be recorded. Responsibility/API, architecture/imports/contracts and route-budget evidence must be reconciled at its recorded scope, including all baseline-reproduced failures and skips above. No whole failed run is labelled passed here. The separately authorized synthetic Azure diagnostic has not been executed by this reviewer and is not a product provider registration.

Windows-native fake qualification is the selected environment. Linux hostile-worker containment, Windows ACL qualification, hardware power loss, backup/restore/migration, real provider costs/dispatch and N5–N9 remain unqualified/deferred. The fake amount-domain proof is representation qualification, not real-provider cost clipping: the hard logical 64 MiB cap and Q=floor(MAX_INTEGER/(64B))=2147483647 keep promoted coordinate/credit sums integer; raw outside-domain claims never enter those aggregates.

**Conclusion:** verified N4 source scope is approved with no open source finding. The broader frontend qualification blocker remains explicit; this is not blanket release readiness. Refresh this review/source identity after any later executable/test correction and reconcile all actual gate evidence before claiming delivery.

## Exact reviewed file hashes

| Repository-relative path | SHA-256 of reviewed working-tree bytes |
| --- | --- |
| `deeptutor/api/contracts/effects_protocol.py` | `0ce966f19cda9d124a1ebf00957eae5521d4b1baf6ea9f11cee37f8f391c3a90` |
| `deeptutor/api/contracts/export.py` | `5d423b3692fb75d2e8f2abe44dcc1bc8252acff98c5d8cd377776f66f7eea304` |
| `deeptutor/api/main.py` | `981d0093cda59dfa635244e6a4c255335e5881d067d6078ccb15d6b4785863da` |
| `deeptutor/api/responsibility_worker_listener.py` | `7e7765c212a0557f74b8186a526cf9ac0f294e9ac10a1d5ff7a140c521dbff59` |
| `deeptutor/api/routers/responsibilities.py` | `75eed8ba3840adc7bc5af5de2c9119896ea4bb32680c2b6276765a3adff086c0` |
| `deeptutor/api/routers/responsibility_effects.py` | `1d553de4f53ef255bb7214de2a9273025ca156e70eb15fb39140f282cf0206a8` |
| `deeptutor/app/container.py` | `28defe97348b33f56952285cdfecd4dbe261bb8ee1dfa356755c44e3256053f3` |
| `deeptutor/services/responsibility/access.py` | `27d359bf398e36d6d73f7955a783b0c693963f0e392efdc5eb77cd02f63538ee` |
| `deeptutor/services/responsibility/effects_accounting.py` | `e5ba7f8b3e019b6a547f7226c2ebabbca93312cd415313ccaa96727cff3fcecf` |
| `deeptutor/services/responsibility/effects_config.py` | `04ad047a282f949fda8f66ee7ba3e2db2c8d4029b59cbfb785ab38f501f773d2` |
| `deeptutor/services/responsibility/effects_dispatcher.py` | `a42590b33e6fde8c40b7d05cf2c852e3fff521becbed0d00322778e48ffc7745` |
| `deeptutor/services/responsibility/effects_models.py` | `139417c489b506cc8106c5347ba746ae8e9c57a61fbd650687baa15c82b8d771` |
| `deeptutor/services/responsibility/effects_owner.py` | `d9e1ea0b1e6a4675f62a0287c259b8ea566f89ca5d62e56ae6ad59f8199ed22f` |
| `deeptutor/services/responsibility/effects_schema.py` | `d882fcc9130f97a257c3634a3e079fd54b3d2915ef13376b103289fcec8aa2a3` |
| `deeptutor/services/responsibility/effects_store.py` | `308f84842ebf2dddb576ed72a87c8fe5677d70bd61ea0ddad89f965b19a91dba` |
| `deeptutor/services/responsibility/effects.py` | `22651cad237f4c84c688a212b269525695bd1f33d572def1c2ea12fa9aaafa9d` |
| `deeptutor/services/responsibility/fake_effect_receiver.py` | `0df68b848270e010e1f1baf50162b332533e9a3349e2f630991a639c7e90d5a1` |
| `deeptutor/services/responsibility/ledger.py` | `d0f5cd4268ededa2f40725d277357ad89643bcf0045aa92b1db77cd3ae44ac90` |
| `deeptutor/services/responsibility/owner.py` | `46286944864332b373b6188ccae01cae61681fb6f0c9d0a1c12ab2b0d667f41c` |
| `deeptutor/services/voice/__init__.py` | `5a2832e02c1eb7924a611b806662378ed742ce52f04fdfd7ac5479062d782a5a` |
| `deeptutor/workers/effects_wire.py` | `6e115021a156b2dc4cc3c37159d1828e5124a0df6542aba9cbef251f72afd230` |
| `deeptutor/workers/synthetic_effect_preparer/__init__.py` | `79dbb28e63ed46a10a1928d982fb3a368f8cd2c200ae1022029238e8e1c9293d` |
| `deeptutor/workers/synthetic_effect_preparer/__main__.py` | `923af5db42875030dd0cf3d2002b68ee75ee4c674034973f68b7761d6a26de39` |
| `deeptutor/workers/synthetic_effect_preparer/client.py` | `009117caf217c91810225ca608ea851325c989aef411b1899546ef6fb729cea9` |
| `deeptutor/workers/synthetic_effect_preparer/guard.py` | `d04f0b4e45fe136984cb23b21a39c16cc1e13bc1a219c9379cbd69ce930e414c` |
| `deeptutor/workers/synthetic_effect_preparer/prepare.py` | `5e09893bdbdf58c57b6bc2d467d80dd093b81288a00dd7c7ac443642f9faf30a` |
| `deeptutor/workers/synthetic_effect_preparer/run.py` | `c72adcfe18d59f2fc94d23e15b098ccb647fdf80684e92d8cbcc073f29c3b65e` |
| `scripts/check_architecture.py` | `1e6114840ec403c107d2f2671d24a675d0aad2caf34ccc5730e1503e494f64b2` |
| `scripts/smoke_effects_azure.py` | `f1aaa12c4084eeb795afdb590145b44d787f7869b121dd8f6d5a634dcc3ec152` |
| `scripts/verify_responsibility_slice.py` | `0f4a855e31d5cb99449464bfb55b695acb742a148dc6559f28b57d091bc1f233` |
| `tests/api/test_canonical_route_surface.py` | `8001d75c491a192baeeca043edcefc92935e1e48a653c706a2c866a694673cd3` |
| `tests/architecture/test_import_boundaries.py` | `76f78335d88022ff62f86078af94728e08df671db84478886e0f4f296d9c3a1a` |
| `tests/responsibility/conftest.py` | `28b1844c6eb706764c76fb79032853b5724ab3079792330d8d304f7b82d84a59` |
| `tests/responsibility/effects_worker_fixture.py` | `4c42e1a49ea92de2ea3e4cf5055cfd899eedbd90e47457775d1d46deae5e3bbe` |
| `tests/responsibility/evaluation_app.py` | `c851db76b45ffc439c4e2d323623b898ca0936459d9b102f162b45cc425923fd` |
| `tests/responsibility/test_accounting_ledger.py` | `360af40d0ebfd158a0811df093a8faf8b87a20a700a0f0b6aebc6935a8cdcd11` |
| `tests/responsibility/test_effects_domain.py` | `7146ba748431bf162d773afdb7549f29b28da58145876016563fea71028e6ef0` |
| `tests/responsibility/test_effects_http.py` | `ef70f4902ba55a4246a2acc40fca79614e9f304706163e3ab7a5a744d377be3a` |
| `tests/responsibility/test_effects_import_boundary.py` | `c1e6ff4311f7ef40fc68f04a676fbffd79c120b016673621f14fadb60b7869b5` |
| `tests/responsibility/test_effects_ledger.py` | `03808aea703bc301d96877dae482bca11cf3be080cf09c55c5527dc9c6ae00a4` |
| `tests/responsibility/test_effects_owner.py` | `4969712bb09b6fb1d51bbf7c77848b109e0275a10cfd79c306672a5b7643bb8a` |
| `tests/responsibility/test_effects_process.py` | `33cbf2a2655249f2f5559e692fe5dd78c17f2f7bb62646ae33faf124e35e85ea` |
| `tests/responsibility/test_effects_worker.py` | `3f9a3c9ffda7fde1a35d36728607b7d8b150cfe5f55b5f9019141e34fc1a1790` |
| `tests/responsibility/test_fake_effect_receiver.py` | `9c1fd1de844472fae74107f7140683ad7ab7d9eb5718c1ad82fad2d81b7c96ac` |
| `tests/responsibility/test_handoff_compat.py` | `efde96c07b00a6938d1809e3ca064c349b7decf42146d0ed33fadd935027e9d6` |
| `tests/responsibility/test_handoff_listener.py` | `4c959042bdccc36bcb03059c017cc1f010425382067f7d7c94407630a89cbbd1` |
| `tests/responsibility/test_http.py` | `63137d41ab148ffba08d33c9998e5a41b4d4945b97e176aa29a0b50404511244` |
| `tests/responsibility/test_integration.py` | `cbe985b06daf9a598cc40217a5eebae48c2adcc16f1c333fec9422d1602e5de4` |
| `web/contracts/generated/api.ts` | `fbceadbb77b6d9ce317b3a56383a51e5d4b3a63e9e9cd4751ece7774c669c159` |
| `web/contracts/schema/openapi.json` | `6fe68c87d0da45e8780825e5036fd90dd17fadc0a440500c5f8e34d9e0fa763f` |
| `web/features/responsibilities/accountingApi.ts` | `fd88777f0dfb545cd3616a605d643a51d9f16ed245a2bd5ee0b53e53a5caca32` |
| `web/features/responsibilities/AccountingSection.tsx` | `84cbc16ef4314406824f97f77011e726209d0318caf29beff2d73195577a77f3` |
| `web/features/responsibilities/combinedAccountingModel.ts` | `26535f13e6022094e4d126db44f8e80648bf649c4eedcd7ec49adbcaf552fcc6` |
| `web/features/responsibilities/CombinedAccountingSection.tsx` | `50fb219b936f150d1da03dc017a1b82a36efcf54d9b041c3066bd20939811bdb` |
| `web/features/responsibilities/EffectRequestForm.tsx` | `264286a37cc0658d881ccddfc188fe1f928fc953bacc45fbf9717d1ae3f0e8b9` |
| `web/features/responsibilities/EffectReview.tsx` | `aa73f386736f2b077afb6c4434594a1c03cf601145bc40f4a16b5f46f3d50d8d` |
| `web/features/responsibilities/effectsApi.ts` | `fe7659adbbc753f9c94a804ad4feee9d6990e9b16dbd46dd951874fb1dd4d345` |
| `web/features/responsibilities/effectsModel.ts` | `0befad6c22b793a7b05099116042a95040555c198d6b8f33393ec6ae26935b49` |
| `web/features/responsibilities/effectsPending.ts` | `7fc051d96706f6bf6d381a03574cd6df90115d7581a6ac0f39042604c76e1f18` |
| `web/features/responsibilities/EffectsSection.tsx` | `20c327e3254f509aa0c5738df061b7bf8fc0b779bb7ae9a9108e8b55378b5780` |
| `web/features/responsibilities/effectsStrings.ts` | `f05a50d9c7b2de88e779be7414c5f6b3e98bb46a85467d49ccc91a66da5f7c56` |
| `web/features/responsibilities/effectsValidation.ts` | `549470ac1d645cfc74dcb195b449c43654d47f3e7aab41b49d0cd26c5cb30668` |
| `web/features/responsibilities/ResponsibilitiesPage.tsx` | `379b73902bda34b68a23114c04bb68e5b3510cc44a22d9168c9a27273d9d81e8` |
| `web/features/responsibilities/useAccounting.ts` | `117d2f8f097988d96ac1e738aaed43b20fb0fffc66391aa630b121593b1ce576` |
| `web/features/responsibilities/useEffects.ts` | `e6e8b68390f92f67880c2175b8f67dc2733373824483a3d401de08fd62af99f4` |
| `web/locales/de/accounting.json` | `c72346ef6cb291d03e06daf8942943798b08b16bc744adc32dd319dbed9c5b89` |
| `web/locales/de/effects.json` | `d2e22f17281504428e3a1ecbd096836d32fd72717b4c9845743525899745b4a4` |
| `web/locales/en/accounting.json` | `7c56b44b307eccb4fd48b0c8d9de447daa037bc40a98aadb852a37fc95e62c8a` |
| `web/locales/en/effects.json` | `18a6d0ef32f7d11b7fbc60c29897ba6c546b82596904378b666aa05292f8b508` |
| `web/locales/fr/accounting.json` | `180e86461844f34aa783d29ecd5906b88eba5631167d507580c120359bd8620d` |
| `web/locales/fr/effects.json` | `79125894f83106921f6bdc90e28f22c241d965e8baa6751140006c1dd1641eff` |
| `web/locales/pl/accounting.json` | `3032d3de9024edda244bbbd018f8b89f50c78fc51f40b396ed0abdd5fa64af03` |
| `web/locales/pl/effects.json` | `de55f7ddef53f22f7f488aa5a308d6aee7c900d286e9fe4d6cd4e2fd1b7af9d0` |
| `web/locales/uk/accounting.json` | `f091b093c27e2e72206bc451be401cc2c1e217e199ee1cf92e12f4b198447a4d` |
| `web/locales/uk/effects.json` | `0f9b6d646b091d5b7bcac2197185648454cd4f6be6ec46f09087c39da3245bf5` |
| `web/locales/zh/accounting.json` | `99ad0ba27c9743054e8df49a70d4ee1b410dc4913cdbc795c1f35d2137fd26b3` |
| `web/locales/zh/effects.json` | `b5d17badcac91a6b18aadf40843a84a5b57c9b917c45be7806c3eb71b4ec4c94` |
| `web/playwright.config.ts` | `327ada400b456130ab8d39e56d1290f14729a9aa32ff224f73f663c5028f8cbb` |
| `web/scripts/i18n_audit.mjs` | `a37969719cf09034adfb2e3df2846145bafc8d67d8b96397122623b607904db1` |
| `web/scripts/i18n_parity.mjs` | `eb8420b52626efb995a87cc098ddcf4d246ea28d1b5739dafa3732e180377dfb` |
| `web/tests/e2e/responsibility-effects.audit.ts` | `bdb391dc3d8d81bd12072ea1848abc4dfbc8c1a6ce409687584cb0a48c868886` |
| `web/tests/fixtures/responsibility-effects.ts` | `7a6ea8dacf4723975079c5eba1018b953ccdc8348a6b9140b93a6ebcf1ae9306` |
| `web/tests/responsibility-combined-accounting.spec.tsx` | `a1b6e61ca8f4b201d131c18da9097fcd0850597e356a4e53c142c51d55461f76` |
| `web/tests/responsibility-effects-model.spec.ts` | `7f2f42f6938c86146e6c0f127d8a8f1a44824a84dd99ad3d044cdd04b95bc50d` |
| `web/tests/responsibility-effects-section.spec.tsx` | `da507fd9852bbecd8bd76c1358b029d2fcb63ca94469116fbaf58a2f77067d00` |
